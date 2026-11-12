"""Refit D/L at T=0 on fixed teleost trees and score matched histories."""

import argparse
import gzip
import json
import statistics
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from fish_root_factorial import f1, module, pair_types, run_arm, sha


def read_gzip(path):
    with gzip.open(path, "rb") as stream:
        return stream.read()


def supported_reassignment(quartets, original, fitted):
    support = 0
    for genes, first in quartets:
        second = set(genes) - set(first)
        cross = [tuple(sorted((a, b))) for a, b in product(first, second)]
        if any(original.get(p) == "transfer" for p in cross) and all(
                fitted.get(p) == "duplication" for p in cross):
            support += 1
    return support


def evaluate(job):
    args, ordinary, reference, evidence, decoder = job
    name = ordinary["family"]
    source = args.ordinary / name
    inputs = source / "inputs"
    for filename, digest in ordinary["input_hashes"].items():
        if sha((inputs / filename).read_bytes()) != digest:
            raise ValueError(f"Input has changed: {name} {filename}")
    baseline = next(row for row in ordinary["rows"] if row["method"] == "aioi_DTLX")
    raw = (source / "aioi_DTLX/aioi.run.json").read_bytes()
    if sha(raw) != baseline["history_sha256"]:
        raise ValueError(f"Ordinary output changed: {name}")
    fitted = json.loads(raw)
    mapping = json.loads((inputs / "mapping.json").read_text())
    work = args.output / name
    work.mkdir()
    newick = fitted["outputs"]["gene_tree_newick"]
    cells = {
        name: run_arm(args, work, inputs, mapping, reference, fitted["model"], newick,
                      ("fit", transfer, "fit"), decoder, model=model, refit=True)
        for name, transfer, model in (("full", "fit", "DTLX"), ("zero", "zero", "DLX"))
    }
    for cell in cells.values():
        if cell["status"] == "success" and abs(cell["scores"]["log_sequence"] - baseline["likelihoods"][0]) > 1e-6:
            raise ValueError(f"Sequence likelihood changed during rate-only refit: {name}")
    zero, full = cells["zero"], cells["full"]
    support = None
    delta = None
    selected_control = "ordinary"
    if full["status"] == "success" and full["scores"]["objective_value"] > baseline["likelihoods"][2]:
        selected_control = "full"
    if zero["status"] == "success":
        document = fitted["outputs"]["reconciliation_document"]
        original = pair_types(document, decoder.native_history(document, mapping), None)
        alternative = {(a, b): kind for a, b, kind in zero["all_pair_events"]}
        support = supported_reassignment(evidence, original, alternative)
        best = (full["scores"]["objective_value"] if selected_control == "full" else baseline["likelihoods"][2])
        delta = zero["scores"]["objective_value"] - best
    return {"family": name, "ordinary_has_transfer": bool(baseline["transfers"]),
            "context_quartets": len(evidence), "supported_quartets": support,
            "delta_joint": delta, "selected_control": selected_control,
            "ordinary": {key: baseline[key] for key in ("tp", "fp", "different_pairs", "same_pairs", "transfers")},
            "cells": cells}


def summarize(results):
    positive = [r for r in results if r["ordinary_has_transfer"]]
    finite = [r for r in positive if r["cells"]["zero"]["status"] == "success"]
    synteny = [r for r in finite if r["supported_quartets"]]
    def selected(r):
        return r["ordinary"] if r["selected_control"] == "ordinary" else r["cells"]["full"]

    return {"families": len(results), "status": {arm: dict(Counter(r["cells"][arm]["status"] for r in results))
                                                 for arm in ("full", "zero")},
            "ordinary_transfer_families": len(positive), "zero_finite_transfer_families": len(finite),
            "f1_ordinary_finite": f1([r["ordinary"] for r in finite]) if finite else None,
            "f1_best_control_finite": f1([selected(r) for r in finite]) if finite else None,
            "f1_zero_finite": f1([r["cells"]["zero"] for r in finite]) if finite else None,
            "synteny_supported_families": len(synteny),
            "median_delta_joint_finite": statistics.median(r["delta_joint"] for r in finite) if finite else None,
            "synteny_supported_within_two_nat": sum(r["delta_joint"] >= -2 for r in synteny),
            "any_finite_within_two_nat": sum(r["delta_joint"] >= -2 for r in finite)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("ordinary", "archive", "nni", "panel", "aioi", "decoder", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    ordinary_bytes = read_gzip(args.archive)
    if ordinary_bytes != (args.ordinary / "summary.json").read_bytes():
        raise ValueError("Ordinary search is not the sealed run")
    ordinary = json.loads(ordinary_bytes)
    if sha(args.aioi.read_bytes()) != ordinary["binaries"]["aioi"] or sha(
            args.decoder.read_bytes()) != ordinary["decoder_sha256"]:
        raise ValueError("Wrong executable or decoder")
    reference_path = args.panel / "reference.json"
    if sha(reference_path.read_bytes()) != json.loads(
            (args.panel / "audit.json").read_text())["outputs"]["reference.json"]:
        raise ValueError("Reference does not match the panel")
    references = json.loads(reference_path.read_text())
    contexts = {r["family"]: r["evidence"] for r in json.loads(read_gzip(args.nni))["rows"]}
    if len(references) != 120 or references.keys() != contexts.keys() or references.keys() != {
            r["family"] for r in ordinary["results"]}:
        raise ValueError("The complete 120-family panel is required")
    decoder = module(args.decoder)
    args.output.mkdir()
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = ((args, r, references[r["family"]], contexts[r["family"]], decoder) for r in ordinary["results"])
        results = list(pool.map(evaluate, jobs))
    summary = summarize(results)
    (args.output / "summary.json").write_text(json.dumps({"summary": summary, "results": results}) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
