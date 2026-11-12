"""Check whether WGD misses retain D-split support across species placements."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "natural_hgt_20261111"))
from run_pilot import execute, sha

DRAW_COUNT = 2048
INPUTS = ("alignment.fasta", "mapping.tsv", "species.nwk")
RATES = ("duplication", "transfer", "loss")


def prepare(archive, output):
    if sha(archive) != json.loads(archive.with_name("execution-audit.json").read_text())["sha256"]:
        raise ValueError("Input archive checksum differs")
    with ZipFile(archive) as zipped:
        cases = json.loads(zipped.read("manifest.json"))["cases"]
        evidence = {row["family"]: row["methods"]["aioi_DTLX"]
                    for row in map(json.loads, zipped.read("results.jsonl").splitlines())}
        for case in cases:
            name = case["family"]
            files = {f"inputs/{name}/{key}": case["inputs"][key] for key in INPUTS}
            for key, field in (("aioi.gene_tree.nwk", "gene_tree_sha256"), ("aioi.run.json", "history_sha256")):
                files[f"results/{name}/aioi_DTLX/{key}"] = evidence[name][field]
            for entry, digest in files.items():
                if sha(Path(zipped.extract(entry, output))) != digest:
                    raise ValueError(f"Checksum mismatch: {entry}")
    return cases


def split_counts(decision):
    by_split = defaultdict(list)
    selected = set()
    for row in decision["supports"]:
        event = row["feature"]
        if event[0] != "D":
            continue
        split = tuple(sorted(tuple(sorted(side)) for side in event[1]))
        assert len(split) == 2 and set(split[0]).isdisjoint(split[1])
        by_split[split].append(int(row["count"]))
        if row["selected"]:
            selected.add(split)
    assert all(sum(counts) <= DRAW_COUNT for counts in by_split.values())
    return by_split, selected


def assess_pair(a, b, truth, by_split, selected):
    def separates(split):
        left, right = split
        return (a in left and b in right) or (b in left and a in right)

    relevant = [placements for split, placements in by_split.items() if separates(split)]
    best_branch = max((max(p) for p in relevant), default=0)
    best_split = max((sum(p) for p in relevant), default=0)
    return {"pair": [a, b], "different_copy": truth,
            "selected_D": any(separates(split) for split in selected),
            "best_placement_count": best_branch, "best_split_count": best_split,
            "only_split_majority": best_split > DRAW_COUNT // 2 >= best_branch}


def evaluate(binary, case, output):
    name = case["family"]
    paths = output / "inputs" / name
    saved = output / "results" / name / "aioi_DTLX"
    original = json.loads((saved / "aioi.run.json").read_text())
    run = output / "audit" / name
    run.mkdir(parents=True)
    rate_file = run / "rates.json"
    rate_file.write_text(json.dumps({key: original["model"]["dtl_parameters"][key] for key in RATES}))
    args = [str(binary), "evaluate", "--species-tree", str(paths / "species.nwk"), "--gene-tree",
            str(saved / "aioi.gene_tree.nwk"), "--alignment", str(paths / "alignment.fasta"),
            "--mapping", str(paths / "mapping.tsv"), "--datatype", case["datatype"], "--model", case["model"],
            "--reconciliation", "DTLX", "--parameter-mode", "fixed", "--dtl-parameters", str(rate_file),
            "--x-rate", f"fixed:{original['model']['eta']}", "--threads", "1", "--root-support", "off",
            "--traceback-mode", "viterbi_derivation", "--event-inference", "conditional", "--event-decoder",
            "sampled", "--event-draws", str(DRAW_COUNT), "--event-candidates", "128", "--event-seed", "0"]
    timing = execute(args, run)
    row = {"family": name, **timing}
    if timing["limit_reason"] or timing["exit_code"] != 0:
        return row | {"status": next(iter(timing["limit_reason"]), "failed")}
    doc = json.loads((run / "stdout.log").read_text())
    decision = doc["event_inference"]
    assert decision["draws"] == DRAW_COUNT
    assert abs(doc["scores"]["objective_value"] - original["scores"]["objective_value"]) <= 1e-7
    by_split, selected = split_counts(decision)
    return row | {"status": "success", "sha256": sha(run / "stdout.log"), "pairs": [
        assess_pair(a, b, truth, by_split, selected) for a, b, truth in case["reference"]
    ]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--aioi", required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir()
    binary = args.aioi.resolve()
    design = HERE / "design.json"
    assert sha(binary) == json.loads(design.read_text())["executable_sha256"]
    cases = prepare(args.archive, output)
    with ThreadPoolExecutor(max_workers=4) as pool, (output / "rows.jsonl").open("w", buffering=1) as stream:
        rows = []
        for row in pool.map(lambda c: evaluate(binary, c, output), cases):
            rows.append(row)
            stream.write(json.dumps(row, allow_nan=False) + "\n")
    complete = [r for r in rows if r["status"] == "success"]
    votes = [(r["family"], p) for r in complete for p in r["pairs"]]
    misses = [(family, p) for family, p in votes if p["different_copy"] and not p["selected_D"]]
    candidates = [(family, p) for family, p in misses if p["only_split_majority"]]
    report = {
        "status_counts": dict(Counter(r["status"] for r in rows)),
        "pairs": len(votes), "missed_D": len(misses), "majority_after_pooling_missed_D": candidates,
        "majority_after_pooling_same_copy": [(f, p) for f, p in votes
                                             if not p["different_copy"] and p["only_split_majority"]],
        "advance": len({f for f, _ in candidates}) >= 2,
        "archive_sha256": sha(args.archive), "design_sha256": sha(design), "binary_sha256": sha(binary),
        "script_sha256": sha(Path(__file__)),
    }
    (output / "summary.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
