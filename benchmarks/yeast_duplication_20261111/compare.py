"""Run and score ordinary searches against independently phased yeast copies."""
import argparse
import importlib.util
import itertools
import json
import random
import sys
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from Bio import Phylo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "natural_hgt_20261111"))
from run_pilot import METHODS, execute, make_command, read_history, sha


def native_splits(path):
    document = json.loads(path.read_text())["outputs"]["reconciliation_document"]
    latent = next(tree for tree in document["trees"] if tree["id"] == "H")
    nodes = {node["id"]: node for node in latent["nodes"]}
    descend = {}

    def visit(key):
        node = nodes[key]
        descend[key] = set().union(*(visit(child) for child in node["children"])) if node["children"] else {node["label"]}
        return descend[key]

    visit(latent["root"])
    splits = []
    for event in document["reconciliations"][0]["events"]:
        if event["type"] == "duplication":
            children = event["annotations"]["ordered_gene_children"]
            if len(children) != 2 or set(children) != set(nodes[event["lower_node"]]["children"]):
                raise ValueError("Native D children differ from reported H")
            splits.append(tuple(descend[child] for child in children))
    return splits


def generax_splits(path):
    root = ET.fromstring(path.read_bytes())
    for node in root.iter():
        node.tag = node.tag.split("}")[-1]
    splits = []

    def visit(node):
        children = [genes for child in node.findall("clade") if (genes := visit(child))]
        events = node.find("eventsRec")
        if events is None:
            raise ValueError("GeneRax node lacks events")
        if events.find("loss") is not None:
            return set()
        if events.find("duplication") is not None and len(children) == 2:
            splits.append(tuple(children))
        if children:
            return set().union(*children)
        if events.find("leaf") is None or not node.findtext("name"):
            raise ValueError("GeneRax observed leaf lacks name")
        return {node.findtext("name")}

    visit(root.find("./recGeneTree/phylogeny/clade"))
    return splits


def overlap_splits(path, mapping):
    splits = []

    def visit(node):
        if node.is_terminal():
            return {node.name}
        left, right = (visit(c) for c in node.clades)
        if {mapping[g] for g in left} & {mapping[g] for g in right}:
            splits.append((left, right))
        return left | right

    visit(Phylo.read(path, "newick").root)
    return splits


def score(splits, tracks):
    expected = frozenset(frozenset(g for g in tracks if tracks[g] == t) for t in (0, 1))
    if len(expected) != 2 or any(not copy for copy in expected):
        raise ValueError("Both WGD copies must be observed")
    cross = set()
    for left, right in splits:
        if left & right:
            raise ValueError("D children share observed genes")
        cross.update(tuple(sorted(pair)) for pair in itertools.product(left, right))
    positive = negative = tp = fp = 0
    for a, b in itertools.combinations(sorted(tracks), 2):
        if tracks[a] != tracks[b]:
            positive += 1
            tp += (a, b) in cross
        else:
            negative += 1
            fp += (a, b) in cross
    return {"exact": any(frozenset(map(frozenset, s)) == expected for s in splits),
            "tp": tp, "fp": fp, "different_pairs": positive, "same_pairs": negative,
            "d_splits": [[sorted(child) for child in s] for s in splits]}


def evaluate_case(case, source, output, binaries, decoder):
    family = case["family"]
    inputs = source / family
    if {name: sha(inputs / name) for name in case["inputs"]} != case["inputs"]:
        raise ValueError(f"Sealed inputs differ for {family}")
    mapping = json.loads((inputs / "mapping.json").read_text())
    if set(case["tracks"]) | set(case["outgroups"]) != set(mapping):
        raise ValueError(f"Label inventory differs for {family}")
    base = {"family": family, "mode": case["mode"], "pillar": case["pillar"]}
    rows = [base | {"method": "Species_overlap", "status": "success"} |
            score(overlap_splits(inputs / "initial.nwk", mapping), case["tracks"])]
    methods = list(METHODS)
    random.Random(20261111 + case["pillar"]).shuffle(methods)
    for method in methods:
        work = output / family / method
        work.mkdir(parents=True)
        command = make_command(method, binaries, case, inputs, work, False)
        row = base | {"method": method, "argv": command} | execute(command, work)
        status = (row["limit_reason"] or [None])[0]
        if status is None and row["exit_code"] == 0:
            try:
                row.update(read_history(method, case, inputs, work, False, decoder))
                splits = (native_splits(work / "aioi.run.json") if method.startswith("aioi_") else
                          generax_splits(work / "generax/reconciliations/family_reconciliated.xml"))
                row.update(score(splits, case["tracks"]))
                status = "success"
            except (ValueError, KeyError, OSError, RuntimeError, ET.ParseError) as error:
                row["validation_error"] = str(error)
                status = "invalid_output"
        row["status"] = status or ("partial" if method.startswith("aioi_") and row["exit_code"] == 6 else "failed")
        rows.append(row)
    print(f"{family} " + " ".join(f"{r['method']}:{r['status']}" for r in rows[1:]), flush=True)
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--aioi", type=Path, required=True)
    p.add_argument("--generax", type=Path, required=True)
    p.add_argument("--decoder", type=Path, required=True)
    a = p.parse_args()
    inputs, output = a.inputs.resolve(), a.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    spec = importlib.util.spec_from_file_location("yeast_history_decoder", a.decoder)
    decoder = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = decoder
    spec.loader.exec_module(decoder)
    binaries = {"aioi": a.aioi.resolve(), "GeneRax": a.generax.resolve()}
    manifest = inputs / "manifest.json"
    (output / "execution.json").write_text(json.dumps({
        "input_sha256": sha(manifest), "decoder_sha256": sha(a.decoder),
        "binaries": {k: {"path": str(v), "sha256": sha(v)} for k, v in binaries.items()},
        "workers": 4, "cpu_threads": 1, "wall_limit_seconds": 180, "rss_watchdog_gib": 6
    }, indent=2) + "\n")
    with (output / "results.jsonl").open("w") as stream, ThreadPoolExecutor(max_workers=4) as pool:
        tasks = pool.map(lambda case: evaluate_case(case, inputs, output, binaries, decoder),
                         json.loads(manifest.read_text())["families"])
        for rows in tasks:
            for row in rows:
                stream.write(json.dumps(row, sort_keys=True, allow_nan=False) + "\n")
            stream.flush()


if __name__ == "__main__":
    main()
