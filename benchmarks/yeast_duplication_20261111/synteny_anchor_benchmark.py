"""Benchmark a single uncertain external anchor against a matched no-anchor control."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from dcs_confirmation import INPUTS, RATES, SPECIES, execute, fit, forward, forward_x1, jc_sequences, nj_start, sha

HEADER = "gene_a\tgene_b\tevent\tprobability\n"


def prune(node, keep):
    if not node["children"]:
        return node if node["label"] in keep else None
    children = [part for c in node["children"] if (part := prune(c, keep)) is not None]
    if len(children) == 1:
        return children[0] | {"length": children[0]["length"] + node["length"]}
    return (node | {"children": children}) if children else None


def truth_splits(node, events, output):
    if not node["children"]:
        return [node["label"]]
    left, right = (truth_splits(c, events, output) for c in node["children"])
    if events[node["id"]]["event"] == "D":
        output.append(sorted((left, right)))
    return sorted(left + right)


def cross_pairs(splits):
    return {tuple(sorted((a, b))) for left, right in splits for a in left for b in right}


def generate(folder, index):
    seed = 812611120 + 10000 * index
    eta = 0. if index < 60 else .2
    masked = index % 60 >= 30
    rng = np.random.default_rng(seed)
    for attempt in range(1, 10001):
        h, events, mapping, _ = forward(SPECIES, RATES, rng)
        species_count = len(set(mapping.values()))
        if 6 <= len(mapping) <= 12 and 4 <= species_count < len(mapping):
            break
    else:
        raise RuntimeError("Synthetic family admission exhausted")
    if masked:
        rng = np.random.default_rng(seed + 127)
        keep = {str(rng.choice(sorted(g for g, s in mapping.items() if s == taxon)))
                for taxon in sorted(set(mapping.values()))}
        h = prune(h, keep)
        mapping = {g: s for g, s in mapping.items() if g in keep}
    truth = []
    if set(truth_splits(h, events, truth)) != mapping.keys():
        raise RuntimeError("Pruned truth and mapping differ")
    blocks = []
    g = forward_x1(h, eta, np.random.default_rng(seed + 301), blocks)
    sequences = jc_sequences(g, 100, np.random.default_rng(seed + 701))
    folder.mkdir()
    (folder / "species.nwk").write_text(SPECIES + "\n")
    (folder / "mapping.tsv").write_text("gene\tspecies\n" + "".join(f"{g}\t{s}\n" for g, s in mapping.items()))
    (folder / "mapping.json").write_text(json.dumps(mapping, sort_keys=True) + "\n")
    (folder / "alignment.fasta").write_text("".join(f">{g}\n{s}\n" for g, s in sequences.items()))
    (folder / "initial.nwk").write_text(nj_start(sequences, seed + 100))
    eligible = [(a, b) for a, b in combinations(sorted(mapping), 2) if mapping[a] != mapping[b]]
    rng = np.random.default_rng(seed + 907)
    pair = eligible[rng.integers(len(eligible))]
    correct = bool(rng.random() < .95)
    anchor = [*pair, "D" if (pair in cross_pairs(truth)) == correct else "other", .95]
    return {"family": folder.name, "seed": seed, "attempt": attempt, "eta": eta,
            "mode": "masked" if masked else "full", "true_x_count": len(blocks),
            "datatype": "dna", "model": "JC", "truth": truth, "genes": sorted(mapping),
            "anchor": anchor, "anchor_correct": correct, "inputs": {name: sha(folder / name) for name in INPUTS}}


def run_probe(probe, work, case, fitted, inputs, result):
    row = {"family": case["family"], "mode": case["mode"], "group": case["group"]}
    if fitted["status"] != "success":
        return row | {"status": "baseline_" + fitted["status"]}
    if any(sha(inputs / name) != expected for name, expected in case["inputs"].items()):
        raise RuntimeError("Sealed inputs changed")
    g, report = result / "aioi.gene_tree.nwk", result / "aioi.run.json"
    if sha(g) != fitted["tree_sha256"] or sha(report) != fitted["run_sha256"]:
        raise RuntimeError("Sealed fit changed")
    work.mkdir()
    sidecar = work / "anchor.tsv"
    entry = case["anchor"]
    sidecar.write_text(HEADER + ("\t".join(map(str, entry)) + "\n" if entry else ""))
    command = [str(probe), str(inputs / "species.nwk"), str(inputs / "mapping.tsv"), str(g), str(report), str(sidecar)]
    row.update(execute(command, work))
    if row["limit_reason"]:
        return row | {"status": row["limit_reason"][0]}
    if row["exit_code"]:
        return row | {"status": "failed", "error": (work / "stderr.log").read_text().strip()}
    output = json.loads((work / "stdout.log").read_text())
    output.pop("reconciliation_document")
    return row | {"status": "success", "output": output}


def real_cases(cache, archive):
    with ZipFile(archive / "pilot-inputs.zip") as zipped:
        inputs = json.loads(zipped.read("manifest.json"))["families"]
    with ZipFile(archive / "pilot-run-evidence.zip") as zipped:
        logs = [json.loads(line) for line in zipped.read("results.jsonl").splitlines()]
    fits = {r["family"]: r for r in logs if r["method"] == "aioi_DTLX" and r["mode"] == "masked"}
    for case in inputs:
        if case["mode"] != "masked":
            continue
        phase = case["tracks"]
        observed = {case["genes"][g]: g for g in phase}
        anchors = sorted({tuple(sorted((observed[a], observed[b])))
                          for a, b, parity, source, _ in case["label_evidence"]
                          if source != "YGOB" and parity == 1 and a in observed and b in observed})
        anchor = [*anchors[0], "D", .95] if anchors else None
        name = case["family"]
        result = fits[name]
        truth = [[sorted(g for g, t in phase.items() if t == v) for v in (0, 1)]]
        case = case | {"anchor": anchor, "group": "yeast", "truth": truth, "genes": sorted(phase)}
        fitted = result | {"tree_sha256": result["gene_tree_sha256"], "run_sha256": result["history_sha256"]}
        yield case, fitted, cache / "inputs" / name, cache / "results" / name / "aioi_DTLX"


def write_jsonl(path, rows):
    with path.open("w") as stream:
        for row in rows:
            print(json.dumps(row, allow_nan=False), file=stream, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("binary", type=Path)
    parser.add_argument("probe", type=Path)
    parser.add_argument("yeast_cache", type=Path)
    parser.add_argument("yeast_archives", type=Path)
    args = parser.parse_args()
    base, binary, probe = args.base.resolve(), args.binary.resolve(), args.probe.resolve()
    (base / "inputs").mkdir(parents=True, exist_ok=False)
    (base / "fit").mkdir()
    (base / "probe").mkdir()
    cases = [generate(base / "inputs" / f"anchor-{i:03}", i) | {"group": "synthetic"} for i in range(120)]
    real = list(real_cases(args.yeast_cache.resolve(), args.yeast_archives.resolve()))
    (base / "manifest.json").write_text(json.dumps({"binary_sha256": sha(binary), "probe_sha256": sha(probe),
                                                   "cases": cases + [r[0] for r in real]}, indent=2) + "\n")
    with ThreadPoolExecutor(max_workers=4) as pool:
        fits = list(pool.map(lambda case: fit(base, binary, case), cases))
        write_jsonl(base / "fit.jsonl", fits)
        jobs = [(case, fitted, base / "inputs" / case["family"], base / "fit" / case["family"])
                for case, fitted in zip(cases, fits, strict=True)] + real
        write_jsonl(base / "probe.jsonl", pool.map(
            lambda job: run_probe(probe, base / "probe" / job[0]["family"], *job), jobs))


if __name__ == "__main__":
    main()
