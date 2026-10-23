#!/usr/bin/env python3
"""Save compact durable evidence after the integrated gates, retaining raw links."""
import hashlib
import json
import os
from pathlib import Path
import re
import statistics
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / "benchmarks/results/performance-round2-20261023"
DOCS = ROOT / "docs/performance_round2_20261023"


def load(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def attempts(rows):
    result = {}
    for method in sorted({row["method"] for row in rows}):
        selected = [row for row in rows if row["method"] == method]
        value = dict(scheduled_rows=len(selected), statuses=dict(Counter(row["status"] for row in selected)),
                     timing_scope="All observed attempts, including truncated timeouts; not equal completed work.")
        for field in ("wall_seconds", "cpu_seconds", "process_peak_rss_bytes"):
            values = [row[field] for row in selected if row.get(field) is not None]
            value[field] = dict(observed=len(values), median=statistics.median(values) if values else None,
                                zero_values=sum(number == 0 for number in values))
        result[method] = value
    return result


def paired_resources(rows, summaries):
    result = []
    for summary in summaries:
        cell = summary["cell"]
        selected = [row for row in rows if row["dataset"] == cell["dataset"]
                    and row["method"] == cell["method"] and row["repetition"] >= 0]
        value = dict(cell=cell, metrics={})
        for field in ("cpu_seconds", "process_peak_rss_bytes"):
            ratios, unavailable = [], []
            for rep in sorted({row["repetition"] for row in selected}):
                pair = {row["variant"]: row for row in selected if row["repetition"] == rep}
                a, b = (pair[name].get(field) for name in ("baseline", "candidate"))
                if a is not None and b is not None and a > 0 and b > 0:
                    ratios.append(b / a)
                else:
                    unavailable.append(rep)
            value["metrics"][field] = dict(ratios=ratios, unavailable_pairs=unavailable,
                median=statistics.median(ratios) if ratios else None,
                minimum=min(ratios) if ratios else None, maximum=max(ratios) if ratios else None)
        result.append(value)
    return result


def main():
    assert os.environ.get("AIOI_ROUND2_LOCK_HELD") == "1", "Use run_serial.py"
    target = DOCS / "evidence.json"
    assert not target.exists(), "Preserve prior readouts"
    validation = {}
    for name in ("working-release", "clean-release", "working-sanitize"):
        receipt = OUT / ("final-" + name + ".json")
        value = load(receipt)
        log = (OUT / ("final-" + name + "-ctest.log")).read_text()
        if name == "clean-release":
            replay = load(OUT / "clean-reference-path-replay.json")
            assert [c["exit_code"] for c in value["commands"]] == [0, 0, 8]
            assert replay["status"] == "pass" and replay["source_files_unchanged"]
            assert "1 tests failed out of 58" in log
            assert "100% tests passed, 0 tests failed out of 1" in (OUT / "clean-reference-path-replay.log").read_text()
            value.update(original_status=value["status"], status="pass-with-existing-reference-path-alias",
                         initial_passed=57, initial_failed=1, replay=replay, ctest_passed=58)
        else:
            assert value["status"] == "pass" and all(c["exit_code"] == 0 for c in value["commands"])
            match = re.search(r"100% tests passed, 0 tests failed out of (\d+)", log)
            assert match
            value.update(ctest_passed=int(match[1]))
        value["receipt_sha256"] = sha(receipt)
        validation[name] = value
    audit = load(OUT / "five-audit.json")
    assert audit["status"] == "pass"
    assert audit["audit_script_sha256"] == sha(HERE / "audit.py")
    assert audit["replay_inventory_sha256"] == sha(OUT / "five-audit-inventory.json")
    assert all(sha(OUT / "audit-work" / path) == digest
               for path, digest in load(OUT / "five-audit-inventory.json").items())
    frozen = load(OUT / "final-working-source.json")
    assert all(sha(ROOT / path) == digest for path, digest in frozen.items())
    selections = {kind: load(OUT / ("final-" + kind + "-selection.json")) for kind in ("working", "clean")}
    selection = load(HERE / "selection.json")
    assert all(value["selection"]["patches"] == selection["patches"]
               and value["selection"]["commit_patches"] == selection["commit_patches"]
               for value in selections.values())
    pairs = {path.parent.name: dict(summary=load(path),
                paired_resources=paired_resources(load(path.with_name("samples.json")), load(path)),
                samples_sha256=sha(path.with_name("samples.json")),
                protocol=load(path.with_name("protocol.json")))
             for path in sorted(OUT.glob("integrated-pairs-*/summary.json"))}
    panels = {name: dict(summary=load(OUT / ("five-" + name) / "summary.json"),
                all_attempts=attempts(load(OUT / ("five-" + name) / "results.json")),
                results_sha256=sha(OUT / ("five-" + name) / "results.json"),
                protocol_sha256=sha(OUT / ("five-" + name) / "protocol.json"))
              for name in ("standing", "aa")}
    audits = [
        "01_edge_scratch/audit.json", "02_derivative_products/actual-audit.json",
        "03_native_clear/audit.json", "04_transition_storage/audit.json",
        "05_positive_initialization/final-rejection-audit.json",
        "06_dtl_mixture_storage/final-audit.json", "07_triangular_rhs/inventory-audit.json",
        "08_canonical_newick/audit.json", "09_optimizer_scratch/final-artifact-audit.json",
        "10_dense_scalar/failure_summary.json",
    ]
    flags = {}
    for name in ("baseline-build", "final-working-release", "final-clean-release", "final-working-sanitize"):
        path = OUT / name / "CMakeFiles/aioi_core.dir/flags.make"
        flags[name] = next(line.partition(" = ")[2] for line in path.read_text().splitlines()
                           if line.startswith("CXX_FLAGS = "))
    assert flags["baseline-build"] == flags["final-working-release"] == flags["final-clean-release"]
    evidence = dict(
        schema="aioi-performance-round2-evidence-1", selection=selection,
        frozen_selections=selections, validation=validation, integrated_pairs=pairs,
        five_method_panels=panels, five_method_audit=audit,
        proposal_audit_sha256={path: sha(OUT / path) for path in audits},
        core_compile_flags=flags,
        binary_sha256={name: sha(OUT / name / "aioi") for name in
                       ("baseline-build", "final-working-release", "final-clean-release")},
        source_manifest_sha256={kind: sha(OUT / ("final-" + kind + "-source.json"))
                               for kind in ("working", "clean")},
        raw_directory=str(OUT),
        limits=["Shared host; kernel/allocation benefits do not prove whole-inference gains.",
                "Working source includes prior unrelated uncommitted extensions; clean source independently validates only the selected commit.",
                "Clean reference tests initially pass57/58; the historical hardcoded-path test passes its isolated1/1 replay with an alias to the same validated binary. No test/source fix is included in this commit.",
                "One repetition of all-five panels is descriptive; equal wall ceilings do not equal consumed CPU/evaluations.",
                "Rejected P07 first parser-failure binaries were overwritten before archival; their logs/source identities remain."])
    target.write_text(json.dumps(evidence, indent=2) + "\n")
    print(target)


if __name__ == "__main__":
    main()
