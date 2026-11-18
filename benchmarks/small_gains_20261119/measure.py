"""Matched single-worker ordinary searches for every factorial arm."""

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "generax_review_20261118"))
import speed
from run_pilot import execute

ARMS = ("base", "A", "B", "AB", "C", "AC", "BC", "ABC")
FIELDS = (
    "status",
    "model",
    "scores",
    "search",
    "outputs",
    "solver",
    "seed_diagnostics",
    "dtlx_initialization",
    "parameter_diagnostics",
    "root_support",
    "reconciliation_state",
    "reconciliation_state_sha256",
    "substitution_Q",
)


def digest(x):
    return hashlib.sha256(x).hexdigest()


def run(cmd, folder, deadline=60):
    cmd = list(map(str, cmd))
    timing = execute(cmd, folder, wall_limit=deadline)
    row = {"usage": timing}
    file = folder / "aioi.run.json"
    if not file.is_file():
        row["error"] = (folder / "stderr.log").read_text()[-500:]
        return row
    doc = json.loads(file.read_text())
    row["status"] = doc["status"]
    scientific = {k: doc[k] for k in FIELDS}
    # The zero-transfer join avoids recipient scratch allocations. Keep their
    # measured footprint separately from the numerical cache/optimization counters.
    if scientific["parameter_diagnostics"] is not None:
        diagnostics = dict(scientific["parameter_diagnostics"])
        row["rate_cache_peak_bytes"] = diagnostics.pop(
            "DTL_rate_cache_peak_accounted_bytes", None
        )
        scientific["parameter_diagnostics"] = diagnostics
    if "event_inference" in doc:
        scientific["event_inference"] = doc["event_inference"]
    if doc.get("traceback"):
        scientific["traceback"] = {
            k: v for k, v in doc["traceback"].items() if k != "seconds"
        }
    row["science"] = digest(
        json.dumps(speed.clean(scientific), sort_keys=True).encode()
    )
    row["trace"] = digest((folder / "aioi.search.jsonl").read_bytes())
    row["tree"] = digest((folder / "aioi.gene_tree.nwk").read_bytes())
    row["evaluations"] = doc["search"]["evaluations"]
    row["physical_seed"] = (doc["seed_diagnostics"] or {}).get(
        "sequence_seed_physical_evaluations"
    )
    return row


def one(binary, command, temp, flags=(), deadline=60):
    with TemporaryDirectory(dir=temp) as folder:
        path = Path(folder)
        cmd = list(command)
        cmd[0] = binary
        cmd[cmd.index("--prefix") + 1] = path / "aioi"
        for flag, value in flags:
            if flag in cmd:
                cmd[cmd.index(flag) + 1] = value
            else:
                cmd.extend([flag, value])
        return run(cmd, path, deadline)


def matches(a, b):
    return (
        a["usage"]["exit_code"] == b["usage"]["exit_code"]
        and not a["usage"]["limit_reason"]
        and not b["usage"]["limit_reason"]
        and all(
            k in a and a[k] == b.get(k)
            for k in ("status", "science", "trace", "tree", "evaluations")
        )
    )


def inventory(standing):
    rows = json.loads((standing / "results.json").read_text())
    by = defaultdict(dict)
    for r in sorted(rows, key=lambda r: r["dataset"]):
        if r["method"].startswith("aioi_"):
            by[r["method"]].setdefault(r["family"], r)
    assert len(by["aioi_DTLX"]) == 20
    return by


def main():
    p = argparse.ArgumentParser()
    for key in ("work", "standing", "binary", "baseline"):
        p.add_argument("--" + key, required=True, type=Path)
    p.add_argument("mode", choices=("factorial", "controls", "parity"))
    args = p.parse_args()
    work = args.work
    by = inventory(args.standing)
    if args.mode == "parity":
        cases = [
            r
            for r in json.loads((args.standing / "results.json").read_text())
            if r["method"].startswith("aioi_")
        ]
    else:
        cases = [
            r
            for m in (
                ("aioi_DTLX",) if args.mode == "factorial" else ("aioi_DL", "aioi_DTL")
            )
            for r in by[m].values()
        ]

    def evaluate_case(item):
        i, r = item
        cmd = json.loads((Path(r["folder"]) / "command.json").read_text())
        arms = (
            ARMS
            if args.mode == "factorial"
            else (
                ("base", "B", "C", "BC")
                if args.mode == "controls"
                else ("release", "retained")
            )
        )
        reps = 6 if args.mode != "parity" else 1
        reference = None
        records = []
        for rep in range(reps):
            order = list(arms)
            if (i // len(arms) + rep) % 2:
                order.reverse()
            start = (i + rep) % len(arms)
            order = order[start:] + order[:start]
            runs = {}
            for arm in order:
                binary = (
                    args.baseline
                    if arm == "release"
                    else args.binary
                    if arm == "retained"
                    else work / "arms" / arm / "aioi"
                )
                flags = (
                    (("--traceback-mode", "viterbi_derivation"),)
                    if args.mode == "parity"
                    else ()
                )
                obs = one(binary, cmd, work, flags)
                runs[arm] = obs
                if reference is None:
                    reference = obs
            record = dict(
                family=r["family"],
                dataset=r["dataset"],
                method=r["method"],
                tips=r["genes"],
                rep=rep,
                order=order,
                runs=runs,
                match=all(matches(reference, x) for x in runs.values()),
            )
            records.append(record)
            if not record["match"]:
                raise RuntimeError(f"Output discrepancy in {r['dataset']} {order}")
        return records

    def save(results):
        with gzip.open(work / (args.mode + ".jsonl.gz"), "wt") as out:
            for i, records in enumerate(results):
                for record in records:
                    out.write(json.dumps(record, allow_nan=False) + "\n")
                out.flush()
                print(i + 1, len(cases), records[0]["dataset"], flush=True)

    if args.mode == "parity":
        # Untimed exact-output validation only.
        with ThreadPoolExecutor(4) as workers:
            save(workers.map(evaluate_case, enumerate(cases)))
    else:
        save(map(evaluate_case, enumerate(cases)))


if __name__ == "__main__":
    main()
