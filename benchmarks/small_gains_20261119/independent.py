"""Paired, held-out ordinary ML measurements with reconstructed inputs and histories."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory

from measure import run, matches

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "generax_review_20261118"))
from cohort import generate, REGIMES
from run_pilot import make_command


def main():
    p = argparse.ArgumentParser()
    for k in ("baseline", "binary", "work"):
        p.add_argument("--" + k, type=Path, required=True)
    args = p.parse_args()
    w = args.work
    evidence = HERE.parents[1] / "docs/validation/generax-review-trials-20261118"
    with gzip.open(evidence / "cohort.jsonl.gz", "rt") as data:
        archive = {r["case"]["family"]: r for r in map(json.loads, data)}
    with gzip.open(evidence / "predictions.jsonl.gz", "rt") as data:
        previous = {r["family"]: r["predictions"] for r in map(json.loads, data)}
    methods = ["aioi_DL", "aioi_DLX", "aioi_DTL", "aioi_DTLX"]
    with gzip.open(w / "independent.jsonl.gz", "wt") as out:
        for i in range(30):
            for g, regime in enumerate(REGIMES):
                with TemporaryDirectory(dir=w) as tmp:
                    inputs = Path(tmp)
                    case = generate(g, i, inputs)
                    name = case["family"]
                    assert case == archive[name]["case"]
                    shuffled = methods.copy()
                    random.Random(case["seed"] + 163).shuffle(shuffled)
                    for k, method in enumerate(shuffled):
                        arms = [("base", args.baseline), ("retained", args.binary)]
                        if (i + g + k) % 2:
                            arms.reverse()
                        results = {}
                        for arm, binary in arms:
                            dest = inputs / (arm + method)
                            dest.mkdir()
                            cmd = make_command(
                                method, {"aioi": binary}, case, inputs, dest, False
                            )
                            assert cmd[cmd.index("--max-evaluations") + 1] == "499971"
                            obs = run(cmd, dest, 180)
                            doc = json.loads((dest / "aioi.run.json").read_text())
                            obs["history_sha256"] = hashlib.sha256(
                                json.dumps(
                                    doc["outputs"]["reconciliation_document"],
                                    sort_keys=True,
                                ).encode()
                            ).hexdigest()
                            obs["same_history"] = (
                                doc["outputs"]["reconciliation_document"]
                                == previous[name][method]["history"]
                            )
                            obs["same_tree"] = (
                                obs["tree"]
                                == archive[name]["runs"][method]["tree_sha256"]
                            )
                            results[arm] = obs
                        fields = (
                            "T2_strict",
                            "D_strict",
                            "X_strict",
                            "negative_FP",
                            "RF_unrooted",
                            "root_correct",
                        )
                        row = dict(
                            family=name,
                            regime=regime,
                            method=method,
                            order=[a[0] for a in arms],
                            runs=results,
                            truth_metrics={
                                f: archive[name]["runs"][method][f] for f in fields
                            },
                            match=matches(results["base"], results["retained"])
                            and all(
                                r["same_history"] and r["same_tree"]
                                for r in results.values()
                            ),
                        )
                        out.write(json.dumps(row) + "\n")
                        out.flush()
                        if not row["match"]:
                            raise ValueError((name, method, results))
            print(i + 1, 30, flush=True)


if __name__ == "__main__":
    main()
