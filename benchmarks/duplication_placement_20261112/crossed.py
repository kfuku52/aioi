"""Run a crossed tree/rate/eta diagnosis on the sealed yeast inputs."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import json
from pathlib import Path
from zipfile import ZipFile

from audit import DRAW_COUNT, HERE, RATES, assess_pair, execute, prepare, sha, split_counts

ARMS = tuple(product(("DTLX", "DL"), ("DTLX", "DL"), ("fitted", "zero")))


def extract_dl(archive, cases, output):
    with ZipFile(archive) as zipped:
        evidence = {row["family"]: row["methods"]["aioi_DL"]
                    for row in map(json.loads, zipped.read("results.jsonl").splitlines())}
        for case in cases:
            family = case["family"]
            for filename, field in (("aioi.gene_tree.nwk", "gene_tree_sha256"), ("aioi.run.json", "history_sha256")):
                entry = f"results/{family}/aioi_DL/{filename}"
                if sha(Path(zipped.extract(entry, output))) != evidence[family][field]:
                    raise ValueError(f"Checksum mismatch: {entry}")


def diagnose(binary, case, output):
    family = case["family"]
    inputs = output / "inputs" / family
    saved = output / "results" / family
    folder = output / "crossed" / family
    folder.mkdir(parents=True)
    models = {k: json.loads((saved / f"aioi_{k}" / "aioi.run.json").read_text())["model"]
              for k in ("DL", "DTLX")}
    for model, doc in models.items():
        (folder / f"{model}.json").write_text(json.dumps({key: doc["dtl_parameters"][key] for key in RATES}))
    row = {"family": family, "arms": {}}
    for tree, rates, eta in ARMS:
        key = "/".join((tree, rates, eta))
        run = folder / key
        run.mkdir(parents=True)
        value = models["DTLX"]["eta"] if eta == "fitted" else 0
        args = [str(binary), "evaluate", "--species-tree", str(inputs / "species.nwk"), "--gene-tree",
                str(saved / f"aioi_{tree}" / "aioi.gene_tree.nwk"), "--alignment", str(inputs / "alignment.fasta"),
                "--mapping", str(inputs / "mapping.tsv"), "--datatype", case["datatype"], "--model", case["model"],
                "--reconciliation", "DTLX", "--parameter-mode", "fixed", "--dtl-parameters", str(folder / f"{rates}.json"),
                "--x-rate", f"fixed:{value}", "--threads", "1", "--root-support", "off",
                "--traceback-mode", "viterbi_derivation", "--event-inference", "conditional", "--event-decoder",
                "sampled", "--event-draws", str(DRAW_COUNT), "--event-candidates", "128", "--event-seed", "0"]
        timing = execute(args, run)
        if timing["limit_reason"] or timing["exit_code"] != 0:
            status = {4: "infeasible", 6: "partial"}.get(timing["exit_code"], "failed")
            row["arms"][key] = timing | {"status": next(iter(timing["limit_reason"]), status)}
            continue
        stdout = run / "stdout.log"
        doc = json.loads(stdout.read_text())
        by_split, selected = split_counts(doc["event_inference"])
        row["arms"][key] = timing | {"status": "success", "sha256": sha(stdout), "pairs": [
            assess_pair(a, b, truth, by_split, selected) for a, b, truth in case["reference"]
        ]}
    return row


def summarize(rows):
    base = "DTLX/DTLX/fitted"
    arms = ["/".join(keys) for keys in ARMS]
    report = {}
    for arm in arms:
        common = [row for row in rows if all(row["arms"][k]["status"] == "success" for k in (base, arm))]
        tables = {}
        for label, k in (("baseline", base), ("counterfactual", arm)):
            pairs = [p for row in common for p in row["arms"][k]["pairs"]]
            tp = sum(p["different_copy"] and p["selected_D"] for p in pairs)
            fp = sum(not p["different_copy"] and p["selected_D"] for p in pairs)
            fn = sum(p["different_copy"] and not p["selected_D"] for p in pairs)
            tables[label] = {"tp": tp, "fp": fp, "fn": fn, "f1": 2 * tp / (2 * tp + fp + fn)}
        new = []
        for row in common:
            for before, after in zip(row["arms"][base]["pairs"], row["arms"][arm]["pairs"], strict=True):
                assert before["pair"] == after["pair"]
                if before["different_copy"] and not before["selected_D"] and after["best_split_count"] > DRAW_COUNT // 2:
                    new.append([row["family"], after["pair"], after["selected_D"]])
        report[arm] = {"status": dict(Counter(row["arms"][arm]["status"] for row in rows)),
                       "common": len(common), **tables, "missed_pairs_new_majority": new}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--aioi", required=True, type=Path)
    args = parser.parse_args()
    output, binary = args.output.resolve(), args.aioi.resolve()
    output.mkdir()
    assert sha(binary) == json.loads((HERE / "design.json").read_text())["executable_sha256"]
    cases = prepare(args.archive, output)
    extract_dl(args.archive, cases, output)
    with ThreadPoolExecutor(max_workers=4) as pool, (output / "rows.jsonl").open("w", buffering=1) as stream:
        rows = []
        for row in pool.map(lambda case: diagnose(binary, case, output), cases):
            rows.append(row)
            stream.write(json.dumps(row, allow_nan=False) + "\n")
    summary = {"arms": summarize(rows), "design_sha256": sha(HERE / "crossed_design.json"),
               "script_sha256": sha(Path(__file__)), "archive_sha256": sha(args.archive), "binary_sha256": sha(binary)}
    (output / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
