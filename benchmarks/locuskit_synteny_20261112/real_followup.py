"""Fresh ordinary and LOCUSKIT-assisted searches on a disjoint real yeast cohort."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import io
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import time
from zipfile import ZipFile

from Bio import Phylo
from Bio.SeqIO.FastaIO import SimpleFastaParser
import numpy as np

from report import METRICS, intervals, optional, rates, split_keys
from run import (
    INPUTS, METHODS, FOCAL_HEADER, context_for, dump, execute, generax_splits, make_command,
    native_splits, read_history, sha,
)
from prepare import AA, POST, PRE, TREE, read_db, source

HERE = Path(__file__).resolve().parent
PROBE_MODELS = ("DL", "DTL", "DTLX")
ARMS = METHODS + tuple(f"aioi_{m}_{a}" for m in PROBE_MODELS for a in ("neutral", "synteny"))
SCOPES = ("heldout", "excluding_input_pair", "all")


def intake(raw, proteins, pilot):
    with read_db(raw / "sources.sqlite3") as db:
        table = source(db, "YGOB-v7-Pillars.tab")
    pillars = [line.split("\t") for line in table.splitlines()]
    assert all(len(row) == 33 for row in pillars)
    memberships = defaultdict(set)
    for i, row in enumerate(pillars, 1):
        for g in row:
            if g != "---":
                memberships[g].add(i)
    seq = {}
    with proteins.open() as stream:
        for title, residues in SimpleFastaParser(stream):
            name, residues = title.split()[0], residues.rstrip("*")
            if len(residues) >= 40 and set(residues) <= AA:
                if name in seq:
                    raise ValueError(f"Repeated usable sequence ID {name}")
                seq[name] = residues
    with ZipFile(pilot) as archive:
        excluded = {r["pillar"] for r in json.loads(archive.read("manifest.json"))["families"]}
    labels = defaultdict(lambda: defaultdict(set))
    for version in (3, 4):
        with read_db(raw / f"independent-flank-labels-v{version}.sqlite3") as db:
            sql = """SELECT gene_a,gene_b,label FROM pairs JOIN families USING(pillar)
                     WHERE status='independent-supported' AND label IN (0,1)"""
            for a, b, label in db.execute(sql):
                if len(memberships[a]) == 1 and memberships[a] == memberships[b]:
                    labels[next(iter(memberships[a]))][tuple(sorted((a, b)))].add(int(label))
    selected = []
    for i, pairs in sorted(labels.items()):
        if i in excluded or any(len(v) > 1 for v in pairs.values()):
            continue
        row = pillars[i - 1]
        def usable(g):
            return g in seq and len(memberships[g]) == 1
        post = {row[c]: sp for sp, cols in POST.items() for c in cols if usable(row[c])}
        pre = {row[c]: sp for sp, c in PRE.items() if usable(row[c])}
        mapping = post | pre
        if not pre or len(mapping) < 4 or len(set(mapping.values())) < 3:
            continue
        known = [(a, b, next(iter(label)) == 0) for (a, b), label in sorted(pairs.items())
                 if a in post and b in post and post[a] != post[b]]
        if known:
            selected.append((i, mapping, pre, known))
    counts = Counter(label for _, _, _, pairs in selected for _, _, label in pairs)
    if len(selected) != 158 or counts != Counter({False: 199, True: 39}):
        raise ValueError(f"Real cohort no longer matches the frozen census: {len(selected)}, {counts}")
    return selected, seq


def prepare(case, proteins, output, tools):
    pillar, full, pre, labels = case
    family = f"pillar{pillar:05d}"
    folder = output / "inputs" / family
    folder.mkdir()
    keys = {gene: f"g{i:03d}" for i, gene in enumerate(sorted(full), 1)}
    mapping = {keys[g]: s for g, s in full.items()}
    raw = "".join(f">{keys[g]}\n{proteins[g]}\n" for g in keys)
    start = time.monotonic()
    result = subprocess.run([tools["mafft"], "--quiet", "--auto", "--thread", "1", "-"],
                            input=raw, text=True, capture_output=True, check=True, timeout=180)
    sequences = dict(SimpleFastaParser(io.StringIO(result.stdout)))
    if set(sequences) != set(mapping) or len(set(map(len, sequences.values()))) != 1:
        raise ValueError(f"MAFFT leaf or column inventory differs for {family}")
    keep = [i for i, col in enumerate(zip(*sequences.values(), strict=True))
            if sum(x != "-" for x in col) * 2 >= len(col)]
    if len(keep) < 40:
        raise ValueError(f"Too few alignment columns for {family}")
    alignment = folder / "alignment.fasta"
    alignment.write_text("".join(f">{gene}\n{''.join(sequences[gene][i] for i in keep)}\n" for gene in mapping))
    dump(folder / "mapping.json", mapping)
    (folder / "mapping.tsv").write_text(FOCAL_HEADER + "".join(f"{g}\t{s}\n" for g, s in mapping.items()))
    (folder / "physical-focals.tsv").write_text(FOCAL_HEADER + "".join(f"{g}\t{s}\n" for g, s in full.items()))
    species = Phylo.read(io.StringIO(TREE), "newick")
    for terminal in species.get_terminals():
        if terminal.name not in mapping.values():
            species.prune(terminal)
    Phylo.write(species, folder / "species.nwk", "newick", plain=True)
    argv = [tools["iqtree"], "-s", alignment, "-m", "WAG", "-T", "1", "--seed", "1",
            "-fast", "--prefix", folder / "seed"]
    with (folder / "iqtree.log").open("w") as log:
        subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=180)
    tree = Phylo.read(folder / "seed.treefile", "newick")
    if {t.name for t in tree.get_terminals()} != set(mapping):
        raise ValueError(f"IQ-TREE changed the leaf inventory for {family}")
    tree.root_at_midpoint()
    for node in tree.find_clades():
        if node is not tree.root:
            node.branch_length = max(node.branch_length, 1e-8)
    Phylo.write(tree, folder / "initial.nwk", "newick", format_branch_length="%1.12f")
    return {"family": family, "pillar": pillar, "datatype": "aa", "model": "WAG",
            "genes": {alias: source for source, alias in keys.items()}, "outgroups": sorted(keys[g] for g in pre),
            "reference": [[*sorted((keys[a], keys[b])), different] for a, b, different in labels],
            "stratum": "contains_D_reference" if any(v for _, _, v in labels) else "same_copy_reference_only",
            "inputs": {name: sha(folder / name) for name in (*INPUTS, "physical-focals.tsv")},
            "sites": len(keep), "leaves": len(mapping), "preparation_wall_s": time.monotonic() - start}


def score(splits, labels, anchor):
    counts = {scope: Counter() for scope in SCOPES}
    endpoints = set(anchor[:2]) if anchor else set()
    for a, b, truth in labels:
        found = any(a in left and b in right or b in left and a in right for left, right in splits)
        counts["all"][truth, found] += 1
        pair = {a, b}
        if pair != endpoints:
            counts["excluding_input_pair"][truth, found] += 1
        if not pair & endpoints:
            counts["heldout"][truth, found] += 1
    return {scope: [counts[scope][status] for status in ((True, True), (False, True), (True, False), (False, False))]
            for scope in SCOPES}


def evaluate(case, base, tools, anchor_design, decoder):
    family = case["family"]
    inputs, work = base / "inputs" / family, base / "results" / family
    if {name: sha(inputs / name) for name in case["inputs"]} != case["inputs"]:
        raise ValueError(f"Inputs changed before {family}")
    work.mkdir()
    prep = work / "context"
    prep.mkdir()
    context = context_for(base, case, inputs, prep, tools, anchor_design)
    anchor = context.get("anchor")
    order = list(METHODS)
    random.Random(20261112 + case["pillar"]).shuffle(order)
    results = {}
    for method in order:
        folder = work / method
        folder.mkdir()
        argv = make_command(method, tools, case, inputs, folder, False)
        record = execute(argv, folder) | {"argv": argv}
        reason = record["limit_reason"]
        if reason or record["exit_code"]:
            record["status"] = reason[0] if reason else ("partial" if method.startswith("aioi_") and record["exit_code"] == 6 else "failed")
        else:
            try:
                record.update(read_history(method, case, inputs, folder, False, decoder))
                splits = (native_splits(folder / "aioi.run.json") if method.startswith("aioi_")
                          else generax_splits(folder / "generax/reconciliations/family_reconciliated.xml"))
                record["splits"] = [[sorted(side) for side in pair] for pair in splits]
                record["counts"] = score(splits, case["reference"], anchor)
                record["status"] = "success"
            except (KeyError, ValueError, RuntimeError, OSError) as error:
                record.update(status="invalid_output", error=str(error))
        results[method] = record
    for model in PROBE_MODELS:
        method = f"aioi_{model}"
        parent = results[method]
        arms = (f"{method}_neutral", f"{method}_synteny")
        if parent["status"] != "success" or context["status"] != "success":
            for arm in arms:
                results[arm] = {"status": "baseline_" + parent["status"] if parent["status"] != "success" else "context_" + context["status"]}
            continue
        try:
            probe = work / (method + "_probe")
            probe.mkdir()
            fitted = work / method
            if sha(fitted / "aioi.run.json") != parent["history_sha256"] or sha(fitted / "aioi.gene_tree.nwk") != parent["gene_tree_sha256"]:
                raise ValueError("Probe fit changed")
            argv = [tools["probe"], inputs / "species.nwk", inputs / "mapping.tsv",
                    fitted / "aioi.gene_tree.nwk", fitted / "aioi.run.json", prep / "anchor.tsv"]
            measure = execute(argv, probe)
            if measure["limit_reason"] or measure["exit_code"]:
                for arm in arms:
                    results[arm] = {"status": measure["limit_reason"][0] if measure["limit_reason"] else "probe_failed",
                                    "probe": measure, "error": (probe / "stderr.log").read_text()[-4000:]}
                continue
            evidence = json.loads((probe / "stdout.log").read_text())
            if split_keys(evidence["baseline"]["duplications"]) != split_keys(parent["splits"]):
                raise ValueError("Probe baseline differs from ordinary history")
            if not anchor and evidence["anchored"] != evidence["neutral"]:
                raise ValueError("Missing evidence must match neutral")
            if model != "DTLX" and any(evidence[arm]["X"] or evidence[arm]["eta"] for arm in ("baseline", "neutral", "anchored")):
                raise ValueError("Unexpected X for no-X model")
            if model == "DL" and any(evidence[arm]["T2"] or evidence[arm]["rates"][1] for arm in ("baseline", "neutral", "anchored")):
                raise ValueError("Unexpected transfer for DL")
            combined = {k: parent[k] + measure[k] + context[k] for k in ("wall_seconds", "cpu_seconds")}
            combined["peak_rss_bytes"] = max(parent["peak_rss_bytes"], measure["peak_rss_bytes"], context["peak_rss_bytes"])
            status = "success" if combined["wall_seconds"] <= 180 else "combined_timeout"
            for arm, field in zip(arms, ("neutral", "anchored"), strict=True):
                splits = evidence[field]["duplications"]
                results[arm] = {"status": status, "splits": splits, "counts": score(splits, case["reference"], anchor),
                                "probe": measure, "profile": evidence["positive_anchor_profile"],
                                **(combined if field == "anchored" else {})}
        except (KeyError, ValueError, RuntimeError, OSError) as error:
            for arm in arms:
                results[arm] = {"status": "invalid_output", "error": str(error)}
    print(family, context.get("anchor"), " ".join(r["status"] for r in results.values()), flush=True)
    return {"family": family, "stratum": case["stratum"], "context": context, "methods": results}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    for name in ("raw", "proteins", "context-cache", "parent-evidence", "aioi", "generax", "probe",
                 "locuskit", "decoder", "diamond", "mafft", "iqtree"):
        p.add_argument("--" + name, type=Path, required=True)
    a = p.parse_args()
    tools = {name: getattr(a, name).resolve() for name in ("aioi", "probe", "locuskit", "diamond", "mafft", "iqtree")}
    tools["GeneRax"] = a.generax.resolve()
    os.environ["PATH"] = str(tools["diamond"].parent) + os.pathsep + os.environ["PATH"]
    out = a.output.resolve()
    out.mkdir(exist_ok=False, parents=True)
    for directory in ("inputs", "results", "yeast"):
        (out / directory).mkdir()
    design = HERE / "real_followup_design.json"
    anchor_design = json.loads((HERE / "design.json").read_text())
    archive = HERE.parents[1] / "docs/validation/yeast-duplication-20261111/pilot-inputs.zip"
    with ZipFile(a.parent_evidence) as zipped:
        prior = json.loads(zipped.read("manifest.json"))
    if sha(a.parent_evidence) != json.loads((HERE / "dl_dtl_design.json").read_text())["basis_sha256"]:
        raise ValueError("Expected exact parent context manifest")
    for filename, key in (("loci.tsv", "locus_sha256"), ("proteins.faa", "flank_fasta_sha256")):
        path = a.context_cache / filename
        if sha(path) != prior["yeast_intake"][key]:
            raise ValueError(f"Context source changed for {filename}")
        shutil.copyfile(path, out / "yeast" / filename)
    for tool in ("aioi", "GeneRax", "diamond", "locuskit"):
        if sha(tools[tool]) != prior["binaries"][tool]["sha256"]:
            raise ValueError(f"Tool changed from the comparison: {tool}")
    if sha(a.decoder) != prior["decoder_sha256"]:
        raise ValueError("Representative history parser changed")
    spec = importlib.util.spec_from_file_location("real_followup_decoder", a.decoder)
    decoder = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = decoder
    spec.loader.exec_module(decoder)
    candidates, sequences = intake(a.raw, a.proteins, archive)
    print("Sealed census", len(candidates), flush=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        cases = list(pool.map(lambda c: prepare(c, sequences, out, tools), candidates))
    dump(out / "manifest.json", {"design_sha256": sha(design), "runner_sha256": sha(Path(__file__)),
                                 "binaries": {k: {"path": str(v), "sha256": sha(v)} for k, v in tools.items()},
                                 "reference_databases": {str(i): sha(a.raw / f"independent-flank-labels-v{i}.sqlite3")
                                                         for i in (3, 4)},
                                 "sources_sha256": sha(a.raw / "sources.sqlite3"),
                                 "focal_protein_sha256": sha(a.proteins), "parent_sha256": sha(a.parent_evidence),
                                 "reference_pilot_sha256": sha(archive), "cases": cases})
    print("Frozen inputs", len(cases), flush=True)
    with (out / "results.jsonl").open("w") as log, ThreadPoolExecutor(max_workers=4) as pool:
        for row in pool.map(lambda c: evaluate(c, out, tools, anchor_design, decoder), cases):
            print(json.dumps(row, allow_nan=False), file=log, flush=True)


if __name__ == "__main__":
    main()
