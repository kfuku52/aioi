"""Verify the retained executable and seal compact evidence for this study."""

import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "generax"))
import fair_compare as fair


def rows(path):
    with gzip.open(path, "rt") as f:
        return [json.loads(line) for line in f]


def verify_standing(folder):
    p = fair.read(folder / "protocol.json")
    datasets = {d["id"]: d for d in p["datasets"]}
    records = fair.read(folder / "results.json")
    for r in records:
        engine = "aioi" if r["method"].startswith("aioi") else "GeneRax"
        expected = fair.identity(
            datasets[r["dataset"]],
            r["method"],
            p["engines"][engine],
            p["config"],
            p["host"],
            r["repetition"],
        )
        entry = fair.cached(Path(r["folder"]), expected)
        assert entry["key"] == r["key"] and fair.sha(r["tree_path"]) == r["tree_sha256"]
    pairs = {(r["dataset"], r["method"]): r for r in records}
    assert len(pairs) == len(records) == len(datasets) * 5 == 560
    return p, pairs


def main():
    p = argparse.ArgumentParser()
    for name in ("base", "work", "out"):
        p.add_argument(name, type=Path)
    args = p.parse_args()
    w = args.work
    args.out.mkdir(parents=True, exist_ok=True)
    engine = fair.read(w / "cohort/identity.json")
    assert (
        fair.sha(args.base / "aioi")
        == engine["aioi"]
        == "3b5f26a9e82279dde5388591ecf453a606e22e044fabc871634cea744c5b7cf3"
    )
    prot, runs = verify_standing(w / "standing")
    _, old = verify_standing(args.base.parent / "five-standing")
    for r in runs.values():
        assert not r["reused"] and r["status"] == "success"
    for key, r in runs.items():
        previous = old[key]
        for field in ("tree_sha256", "metrics", "objective", "eta"):
            assert r[field] == previous[field]
        if r["method"].startswith("aioi"):
            a, b = Path(r["folder"]), Path(previous["folder"])
            assert (a / "aioi.search.jsonl").read_bytes() == (
                b / "aioi.search.jsonl"
            ).read_bytes()
            x, y = [fair.read(f / "aioi.run.json") for f in (a, b)]
            for field in (
                "model",
                "scores",
                "outputs",
                "search",
                "reconciliation_state_sha256",
            ):
                assert x[field] == y[field]
    audit = dict(
        executables=engine,
        host=prot["host"],
        standing=dict(
            statuses=Counter(r["status"] for r in runs.values()),
            compared=len(runs),
            reused=0,
            matched_tree_and_metrics=len(runs),
            matched_native_traces=336,
        ),
        controls={},
        parity={},
    )
    for mode, n in (("guards", 6), ("parity", 112)):
        pairs = rows(w / (mode + ".jsonl.gz"))
        assert len(pairs) == n
        for pair in pairs:
            a, b = pair["runs"]["release"], pair["runs"]["seed"]
            assert all(a[k] == b[k] for k in ("tree", "science", "trace", "logical"))
            assert (
                a["measurement"]["exit_code"]
                == b["measurement"]["exit_code"]
                == (6 if pair.get("control") == "tight" else 0)
            )
            if mode == "guards":
                audit["controls"][pair["control"]] = dict(
                    exit=a["measurement"]["exit_code"],
                    physical=b["physical"],
                    logical=b["logical"],
                )
        if mode == "parity":
            audit["parity"] = dict(
                matching_trees_likelihood_rates_histories_events_and_search=n,
                successful=n,
            )
    for dest, src in {
        "cohort.jsonl.gz": "cohort/rows.jsonl.gz",
        "root-scores.jsonl.gz": "roots/rows.jsonl.gz",
        "transfer-grid.jsonl.gz": "transfer/rows.jsonl.gz",
        "target-trace.json": "trace/summary.json",
        "stall-identity.json": "stall-identity/summary.json",
        "probe.jsonl.gz": "probe.jsonl.gz",
        "guard-pairs.jsonl.gz": "guards.jsonl.gz",
        "parity.jsonl.gz": "parity.jsonl.gz",
        "timing.jsonl.gz": "timing.jsonl.gz",
        "timing-overlapping-load.jsonl.gz": "timing-overlapping-load.jsonl.gz",
        "specific-checks.json": "specific-checks.json",
        "standing-summary.json": "standing/summary.json",
    }.items():
        if dest == "timing-overlapping-load.jsonl.gz" and not (w / src).exists():
            continue
        shutil.copyfile(w / src, args.out / dest)
    with gzip.open(args.out / "standing-rows.jsonl.gz", "wt") as f:
        for r in runs.values():
            f.write(json.dumps(r) + "\n")
    audit["prototype_sha256"] = {
        label: fair.sha(w / label / "aioi")
        for label in ("seed", "probe", "trace", "stall-identity")
    }
    audit["checksums"] = {
        f.name: fair.sha(f)
        for f in args.out.iterdir()
        if f.is_file() and f.name != "audit.json"
    }
    (args.out / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")


if __name__ == "__main__":
    main()
