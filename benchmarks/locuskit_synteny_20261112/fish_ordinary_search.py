"""Measure which synteny-supported splits survive the ordinary six searches."""

import argparse
import csv
import gzip
import importlib.util
import json
import random
import shutil
import statistics
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations, product
from pathlib import Path

from Bio import Phylo

from diagnose_fish_nni import count_supported, graph, quartet, sha, split_key

BENCHMARKS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BENCHMARKS / "yeast_duplication_20261111"))
from compare import generax_splits, native_splits, score  # noqa: E402
from run_pilot import METHODS, execute, make_command, read_history  # noqa: E402


def module(path):
    spec = importlib.util.spec_from_file_location("fish_benchmark_history", path)
    result = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = result
    spec.loader.exec_module(result)
    return result


def prepare(inputs, panel, nni, family, initial, reference):
    inputs.mkdir()
    source = panel / "families" / family
    with (source / "mapping.tsv").open(newline="") as stream:
        mapping = {row["gene"]: row["species"] for row in csv.DictReader(stream, delimiter="\t")}
    groups = {gene: track for track, key in enumerate(("A", "B")) for gene in reference[key]}
    if set(mapping) != {*groups, reference["outgroup"]}:
        raise ValueError(f"Wrong reference inventory: {family}")
    for name, digest_key, destination in (("alignment.faa", "align_sha256", "alignment.fasta"),
                                          ("initial.treefile", "start_sha256", "unrooted.nwk")):
        file = nni / family / name
        if sha(file.read_bytes()) != initial[digest_key]:
            raise ValueError(f"Prepared input changed: {file}")
        shutil.copyfile(file, inputs / destination)
    shutil.copyfile(source / "mapping.tsv", inputs / "mapping.tsv")
    (inputs / "mapping.json").write_text(json.dumps(mapping, sort_keys=True) + "\n")
    species = Phylo.read(panel / "species-full.nwk", "newick")
    for tip in list(species.get_terminals()):
        if tip.name not in mapping.values():
            species.prune(tip)
    if {t.name for t in species.get_terminals()} != set(mapping.values()):
        raise ValueError(f"Species tree lacks a focal taxon: {family}")
    for node in species.get_nonterminals():
        node.name = None
        if len(node.clades) != 2:
            raise ValueError(f"Species tree is not binary after pruning: {family}")
    Phylo.write(species, inputs / "species.nwk", "newick", plain=True)
    tree = Phylo.read(inputs / "unrooted.nwk", "newick")
    tree.root_at_midpoint()
    for node in tree.find_clades():
        if node is not tree.root:
            node.branch_length = max(node.branch_length, 1e-8)
    Phylo.write(tree, inputs / "initial.nwk", "newick", format_branch_length="%1.12f")
    if split_key(*graph(tree)) != tuple(tuple(side) for side in initial["initial"]):
        raise ValueError(f"Midpoint changed the unrooted topology: {family}")
    return groups


def one_method(method, tools, inputs, output, decoder, tracks, reference, evidence, atlas):
    output.mkdir()
    family = {"datatype": "aa", "model": "WAG"}
    args = make_command(method, tools, family, inputs, output, False)
    row = {"method": method, **execute(args, output), "argv": args}
    if row["limit_reason"]:
        return row | {"status": row["limit_reason"][0]}
    if row["exit_code"]:
        status = "partial" if method.startswith("aioi_") and row["exit_code"] == 6 else "failed"
        return row | {"status": status, "error": (output / "stderr.log").read_text()[-1200:]}
    try:
        row.update(read_history(method, family, inputs, output, False, decoder))
        if method.startswith("aioi_"):
            splits = native_splits(output / "aioi.run.json")
            treefile = output / "aioi.gene_tree.nwk"
        else:
            splits = generax_splits(output / "generax/reconciliations/family_reconciliated.xml")
            treefile = output / "generax/results/family/geneTree.newick"
        tree = Phylo.read(treefile, "newick")
        bipartitions = split_key(*graph(tree))
        lost = {q for q in evidence if not count_supported(bipartitions, (q,))}
        matches_atlas = len(lost & atlas)
        root = any(tip.is_terminal() and tip.name == reference["outgroup"]
                   for tip in tree.root.clades)
        return row | {"status": "success", **score(splits, tracks), "evidence": len(evidence),
                      "lost": len(lost), "lost_atlas_concordant": matches_atlas,
                      "lost_quartets": sorted(lost), "outgroup_root": root,
                      "atlas_quartets": len(atlas), "atlas_matched": count_supported(bipartitions, atlas)}
    except (ValueError, KeyError, RuntimeError, OSError, ET.ParseError) as error:
        return row | {"status": "invalid_output", "error": str(error)}


def evaluate(job):
    family, reference, panel, nni, initial, output, tools, decoder = job
    destination = output / family
    destination.mkdir()
    inputs = destination / "inputs"
    try:
        tracks = prepare(inputs, panel, nni, family, initial, reference)
    except (ValueError, OSError) as error:
        return {"family": family, "input_hashes": {}, "rows": [
            {"method": method, "status": "missing", "error": str(error)} for method in METHODS]}
    evidence = {(tuple(genes), tuple(resolution)) for genes, resolution in initial["evidence"]}
    atlas = {quartet(a, b) for a, b in product(combinations(reference["A"], 2),
                                              combinations(reference["B"], 2))}
    methods = list(METHODS)
    random.Random(2026111300 + int(family.rsplit("_", 1)[1])).shuffle(methods)
    rows = [one_method(method, tools, inputs, destination / method, decoder, tracks, reference,
                       evidence, atlas) for method in methods]
    print(f"{family} " + " ".join(f"{r['method']}={r['status']}" for r in rows), flush=True)
    return {"family": family, "input_hashes": {p.name: sha(p.read_bytes()) for p in sorted(inputs.iterdir())},
            "rows": rows}


def aggregate(results):
    summary = {}
    for method in METHODS:
        observations = [row for family in results for row in family["rows"] if row["method"] == method]
        success = [r for r in observations if r["status"] == "success"]
        counts = {k: sum(r[k] for r in success) for k in ("tp", "fp", "different_pairs", "same_pairs",
                  "lost", "lost_atlas_concordant", "atlas_quartets", "atlas_matched")}
        tp, fp = counts["tp"], counts["fp"]
        fn = counts["different_pairs"] - tp
        summary[method] = {"statuses": dict(Counter(r["status"] for r in observations)), **counts,
                           "evidence_families": sum(bool(r["evidence"]) for r in success),
                           "lost_families": sum(bool(r["lost"]) for r in success),
                           "outgroup_root": sum(r["outgroup_root"] for r in success),
                           "transfer_outputs": sum(len(r["transfers"]) for r in success),
                           "copy_split_f1": 2 * tp / (2 * tp + fp + fn) if tp or fp or fn else None,
                           **{key: statistics.median(r[key] for r in success) if success else None
                              for key in ("wall_seconds", "cpu_seconds", "peak_rss_bytes")}}
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path)
    parser.add_argument("nni", type=Path)
    parser.add_argument("archived_nni", type=Path)
    parser.add_argument("aioi", type=Path)
    parser.add_argument("generax", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--decoder", required=True, type=Path)
    args = parser.parse_args()
    binaries = {"aioi": args.aioi.resolve(), "GeneRax": args.generax.resolve()}
    binary_hashes = {k: sha(p.read_bytes()) for k, p in binaries.items()}
    if (binary_hashes["aioi"] != "e4770ec8cc89ee37afdb255373089c0adb70c5534a8f77cb5c09e74fc19f25f5"
            or binary_hashes["GeneRax"] != "41253862cefa911e09a4f075521f3cfc5fbc982ec79fe32307ae8c35c099b4b7"):
        raise ValueError("Benchmark binaries do not match the registered executables")
    decoder_hash = sha(args.decoder.read_bytes())
    if decoder_hash != "13168b5a32ecb7f95e252ba63777bce4fc97583cb869c2c32bf4b04d4044e721":
        raise ValueError("History decoder does not match the registered parser")
    decoder = module(args.decoder)
    with gzip.open(args.archived_nni, "rb") as stream:
        archived = stream.read()
    if sha(archived) != sha((args.nni / "summary.json").read_bytes()):
        raise ValueError("Initial fit inventory changed")
    initial = {r["family"]: r for r in json.loads(archived)["rows"] if r["status"] == "success"}
    reference_path = args.panel / "reference.json"
    references = json.loads(reference_path.read_text())
    frozen = json.loads((args.panel / "audit.json").read_text())["outputs"]
    if sha(reference_path.read_bytes()) != frozen["reference.json"] or sha(
            (args.panel / "species-full.nwk").read_bytes()) != frozen["species-full.nwk"]:
        raise ValueError("Reference or species tree differs from the panel audit")
    if len(references) != 120 or initial.keys() != references.keys():
        raise ValueError("Expected the complete fish panel")
    for name in references:
        filename = f"families/{name}/mapping.tsv"
        if sha((args.panel / filename).read_bytes()) != frozen[filename]:
            raise ValueError(f"Focal mapping changed: {name}")
    args.output.mkdir()
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(evaluate, ((name, references[name], args.panel, args.nni,
                                           initial[name], args.output, binaries, decoder)
                                          for name in sorted(references))))
    summary = aggregate(results)
    (args.output / "summary.json").write_text(json.dumps({"summary": summary, "results": results,
                                                         "binaries": binary_hashes,
                                                         "decoder_sha256": decoder_hash}, indent=2) + "\n")
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
