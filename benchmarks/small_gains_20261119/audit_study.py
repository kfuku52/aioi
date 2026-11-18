"""Validate complete standing inventories before archiving paired study evidence."""

import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import shutil
import sys

from measure import HERE, digest

sys.path.insert(0, str(HERE.parent / "generax_review_20261118"))
from audit import verify_standing


def main():
    p = argparse.ArgumentParser()
    for key in ("work", "previous", "out"):
        p.add_argument(key, type=Path)
    args = p.parse_args()
    work, out = args.work, args.out
    old_protocol, before = verify_standing(args.previous)
    protocol, after = verify_standing(work / "standing")
    assert set(before) == set(after)
    fields = ("tree_sha256", "metrics", "status", "objective", "eta")
    for key, row in after.items():
        other = before[key]
        assert not row["reused"] and row["status"] == "success"
        assert all(row[k] == other[k] for k in fields)
        if row["method"].startswith("aioi_"):
            a, b = Path(other["folder"]), Path(row["folder"])
            assert (a / "aioi.search.jsonl").read_bytes() == (
                b / "aioi.search.jsonl"
            ).read_bytes()
            x, y = [json.loads((d / "aioi.run.json").read_text()) for d in (a, b)]
            assert all(
                x[k] == y[k]
                for k in (
                    "model",
                    "scores",
                    "search",
                    "outputs",
                    "root_support",
                    "reconciliation_state_sha256",
                )
            )
        else:
            assert row["external_stats"] == other["external_stats"]

    with gzip.open(out / "standing-rows.jsonl.gz", "wt") as f:
        for row in after.values():
            f.write(json.dumps(row) + "\n")
    for name in (
        "factorial.jsonl.gz",
        "controls.jsonl.gz",
        "independent.jsonl.gz",
        "parity.jsonl.gz",
        "guards.json",
        "protein-guard.json",
    ):
        shutil.copyfile(work / name, out / name)
    shutil.copyfile(work / "standing/summary.json", out / "standing-summary.json")
    bundle = HERE.parents[1] / "aioi_codex_spec_v0.3.0"
    checksums = json.loads((bundle / "manifest_sha256.json").read_text())["files"]
    assert all(digest((bundle / k).read_bytes()) == v for k, v in checksums.items())
    log_names = ("reference", "san-tests", "retest", "san-retest")
    tests = {
        k: [
            s
            for s in (work / (k + ".log")).read_text().splitlines()
            if "100% tests passed" in s
        ]
        for k in log_names
    }
    assert all(len(lines) == 1 for lines in tests.values())
    arms = {
        entry.name: digest((entry / "aioi").read_bytes())
        for entry in (work / "arms").iterdir()
        if entry.is_dir()
    }
    result = dict(
        host=protocol["host"],
        config=protocol["config"],
        before=old_protocol["engines"],
        after=protocol["engines"],
        development_arms=arms,
        guards={
            r["control"]: r["runs"]["retained"]["status"]
            for r in json.loads((work / "guards.json").read_text())
            if r["match"]
        },
        standing=dict(
            statuses=Counter(r["status"] for r in after.values()),
            reused=0,
            both_inventories=len(after),
            exact_tree_metrics=len(after),
            exact_native_scientific_fields_and_ordered_traces=sum(
                r["method"].startswith("aioi_") for r in after.values()
            ),
        ),
        tests=tests,
        original_spec_files=len(checksums),
        evidence_sha256={
            f.name: digest(f.read_bytes())
            for f in sorted(out.iterdir())
            if f.is_file() and f.name != "audit.json"
        },
    )
    assert len(result["guards"]) == 11
    (out / "audit.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
