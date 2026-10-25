#!/usr/bin/env python3
"""Report historical screening and superseded integration, never final checks.

Use --historical-root with the original absolute results directory. The current
joint candidate adds P02/P11/P12; P10 is already in its upstream base. This
writer deliberately does not update implementation_status or five_method docs.
The old 23-cell integration must finish before any report is written.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import statistics

from setup import OUT, ROOT

PROPOSALS = {
    "p01": "Borrow root partial/scaling arrays",
    "p02": "Hoist shared-root category log weights",
    "p03": "Cache zero-rate edge dot products",
    "p04": "Hoist eigenbasis square roots",
    "p05": "Bounded 20-state transition scratch",
    "p06": "Skip zero-transfer recipient aggregation",
    "p07": "Memoize recipient means",
    "p08": "Precompute transfer-solver reciprocals",
    "p09": "Avoid SPR adjacency-vector copies",
    "p10": "Fixed two-child root snapshot",
    "p11": "Reserve binary Newick string capacity",
    "p12": "Reuse private quasi-Newton work vectors",
}
TRADEOFFS = {
    "p01": "The arrays are lightweight spans; there is no payload copy to remove.",
    "p02": "One category-sized temporary allocation is added per call; only the opt-in shared-root path at >=1000 taxa benefits.",
    "p03": "Public inside/outside arrays are mutable; a stale cache changes existing behavior and incomplete-profile callers.",
    "p04": "Small constant setup saving; representative profile regressions and no allocation benefit.",
    "p05": "Larger stack scratch removes AA allocations, but the DNA control regresses and AA wall improvement is inconsistent.",
    "p06": "Preserving extreme/nonfinite/signed-zero inputs requires another scan; derivatives with respect to transfer can be nonzero at T=0.",
    "p07": "Safe ownership/budget design is required; about 62.5 MiB of extra means at 1999 states and 4096 entries duplicates existing reuse.",
    "p08": "Reciprocal multiplication changes rounded results and can change residual acceptance; numerical gates take priority.",
    "p09": "Allocation savings alone do not pass the repeatable same-condition wall gate.",
    "p10": "A two-element array replaces the owning vector; the same change is already upstream, so it is not a new joint-candidate patch.",
    "p11": "Reserve is overflow-guarded and limited to binary output without lengths; length formatting remains a control.",
    "p12": "Private scratch capacity persists across iterations; about 2*n doubles can overlap a later gradient. No RSS saving is claimed.",
}
NEW = ("p02", "p11", "p12")
OLD = ("p02", "p10", "p11", "p12")
STATUS_KEYS = ("success", "partial", "timeout", "failed", "missing", "unrun", "other")


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(value, message):
    if not value:
        raise RuntimeError(message)


def artifact(path):
    path = Path(path)
    return dict(path=str(path), sha256=sha(path), bytes=path.stat().st_size)


def checked_artifact(saved):
    path = Path(saved["path"])
    require(path.is_file() and sha(path) == saved["sha256"], "Changed/missing historical artifact: " + str(path))
    if "bytes" in saved:
        require(path.stat().st_size == saved["bytes"], "Historical artifact size differs: " + str(path))


def counts(values):
    found = Counter(values)
    result = {key: found.pop(key, 0) for key in STATUS_KEYS[:-1]}
    result["other"] = sum(found.values())
    return result


def count_text(value):
    return " / ".join(str(value.get(key, 0)) for key in STATUS_KEYS)


def number(value):
    return "not scheduled" if value is None else format(value, ".4f")


def plain(value):
    return str(value).replace("|", "\\|").replace("\n", " ")


def key(item):
    cell = item["cell"]
    return cell["proposal"], cell["kernel"], tuple(cell["args"])


def label(item):
    return item["cell"]["proposal"] + " / " + " ".join(item["cell"]["args"])


def command_receipt(record, scope):
    require(record.get("status") == "pass" and record.get("commands"), scope + " has not passed")
    require(all(row["exit_code"] == 0 for row in record["commands"]), scope + " contains a failed required command")


def ctest(path, expected=None):
    matches = re.findall(r"(\d+)% tests passed, (\d+) tests failed out of (\d+)", Path(path).read_text())
    require(matches, "Missing CTest completion summary: " + str(path))
    percent, failed, total = map(int, matches[-1])
    require(percent == 100 and failed == 0 and total > 0, "Historical CTest did not pass: " + str(path))
    require(expected is None or total == expected, "Historical CTest denominator differs: " + str(path))
    return dict(passed=total, total=total, failed=failed, log=artifact(path))


def series(history, name, expected_cells):
    directory = history / name
    plan, summary = read(directory / "plan.json"), read(directory / "summary.json")
    require(len(plan["cells"]) == len(summary) == expected_cells, name + " is not complete")
    require(plan["repetitions"] == 7 and plan["warmup_pairs"] == 1, name + " changed its registered repetitions")
    planned = {cell["id"]: cell for cell in plan["cells"]}
    require(len(planned) == expected_cells and {item["cell"]["id"] for item in summary} == set(planned), name + " cell inventory differs")
    statuses = dict(timed_and_warmup=[], allocation=[], calibration=[])
    result = []
    for original in summary:
        cell = original["cell"]
        folder = directory / cell["id"]
        require(cell == planned[cell["id"]], "Measured cell differs from its saved plan")
        rows = read(folder / "rows.json")
        require(len(rows) == 16 and len({(row["repetition"], row["variant"]) for row in rows}) == 16,
                "Missing/duplicate measured process records: " + str(folder))
        require(original["exact"] and not original["failures"] and len(original["pairs"]) == 7,
                "Historical exact-work gate failed: " + str(folder))
        require(original["median_wall_ratio"] == statistics.median(pair["wall"] for pair in original["pairs"])
                and original["median_cpu_ratio"] == statistics.median(pair["cpu"] for pair in original["pairs"])
                and original["improving_pairs"] == sum(pair["wall"] < 1 for pair in original["pairs"]), "Historical paired summary is inconsistent")
        require(all(row["exit_code"] == 0 and row["binary_sha256"] == sha(row["command"][0]) for row in rows),
                "Historical measured process failed or executable changed")
        probes = original["probes"]
        require(set(probes) == {"baseline", cell["proposal"]} and all(row["exit_code"] == 0 for row in probes.values()), "Historical allocation probe failed")
        before, after = [probes[variant]["result"] for variant in ("baseline", cell["proposal"])]
        for field in ("correctness_fingerprint", "input_sha256", "operations_per_loop", "callbacks_per_loop", "result", "output_bytes"):
            require(before.get(field) == after.get(field), "Allocation-probe scientific/work mismatch: " + field)
        calibration = read(folder / "calibration-baseline.json")
        require(calibration["exit_code"] == 0, "Historical baseline calibration failed")
        for category, data in (("timed_and_warmup", rows), ("allocation", probes.values()), ("calibration", [calibration])):
            statuses[category].extend("success" if row["exit_code"] == 0 else "timeout" if row["exit_code"] == "timeout" else "failed" for row in data)
        item = dict(original)
        item.update(raw_directory=str(folder), raw_rows=artifact(folder / "rows.json"),
                    allocations=dict(before=before["allocation_count"], after=after["allocation_count"],
                                     before_bytes=before["allocation_bytes"], after_bytes=after["allocation_bytes"],
                                     operations=before.get("allocation_probe_operations", before["operations_per_loop"])))
        result.append(item)
    return dict(plan=plan, cells=result, process_statuses={category: counts(values) for category, values in statuses.items()},
                records=[artifact(directory / "plan.json"), artifact(directory / "summary.json")])


def benefit(item):
    return item["improving_pairs"] >= 6 and (item["median_wall_ratio"] <= .95 or
            (item["allocations"]["after"] < item["allocations"]["before"] and item["median_wall_ratio"] < 1))


def pending_workflow(history, directory, expected_slots):
    folder = history / directory
    rows_path = folder / ("rows.json" if directory == "inference-pairs" else "results.json")
    rows = read(rows_path) if rows_path.is_file() else []
    actual = counts(row["status"] for row in rows)
    missing = max(0, expected_slots - len(rows))
    return dict(status="missing" if not rows else "superseded-records-retained", disposition="superseded",
                planned_slots=expected_slots, observed_rows=len(rows), planned_missing_slots=missing,
                observed_statuses=actual, rows=rows, raw_rows=artifact(rows_path) if rows_path.is_file() else None,
                scope="Unstarted/superseded historical workflow; not a final joint-source check")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--historical-root", required=True, type=Path)
    args = parser.parse_args()
    history = args.historical_root.expanduser()
    require(history.is_absolute() and history.is_dir() and history != OUT,
            "Pass the original absolute historical results directory, distinct from this worktree's OUT")
    old_repo = history.parents[2]
    baseline, build = read(history / "baseline.json"), read(history / "build.json")
    selection = read(history / "selection.json")
    command_receipt(baseline, "Old screening baseline")
    command_receipt(build, "Old isolated proposal builds")
    require(baseline["base"] == "2814e623f442e142275b6ba9ccd88cc2b7c87614", "Unexpected original screening base")
    require(set(selection["selected"]) == set(OLD) and set(selection["decisions"]) == set(PROPOSALS), "Historical twelve-proposal decision inventory differs")
    assessments = {}
    for proposal in PROPOSALS:
        relative = "docs/performance_12_20261025/" + proposal + "/report.md"
        original, copied = old_repo / relative, ROOT / relative
        expected = build["source_snapshots"]["docs/" + proposal + "/report.md"]["sha256"]
        require(sha(original) == sha(copied) == expected, "Agent assessment copy differs: " + proposal)
        assessments[proposal] = dict(historical=artifact(original), current_copy=artifact(copied))
    initial, confirmation = series(history, "initial", 37), series(history, "confirmation", 31)
    screening_audit = read(history / "measurement-audit-initial-confirmation.json")
    require(screening_audit["status"] == "pass" and screening_audit["series"] == ["initial", "confirmation"]
            and screening_audit["checks"] == dict(complete_cells=68, timed_process_records=1088, exact_allocation_probe_pairs=68),
            "Historical screening independent audit denominator differs")
    first, second = {key(item): item for item in initial["cells"]}, {key(item): item for item in confirmation["cells"]}
    require(len(first) == 37 and len(second) == 31 and set(second) <= set(first), "Historical repeated conditions differ")
    gates = {}
    for proposal in OLD:
        cells = [item for item in confirmation["cells"] if item["cell"]["proposal"] == proposal]
        qualifying = [item["cell"]["args"] for item in cells if benefit(item) and benefit(first[key(item)])]
        regressions = [item["cell"]["args"] for item in cells if item["median_wall_ratio"] > 1.03]
        gates[proposal] = dict(same_condition_benefit=qualifying, confirmation_regressions_above_3_percent=regressions,
                               passed=bool(qualifying) and not regressions)
        require(gates[proposal]["passed"], "Historical same-condition two-series gate failed: " + proposal)
    attempts = [(path, read(path)) for path in (history / "optimizer-verification").glob("*/result.json")]
    passed = [(path, value) for path, value in attempts if value.get("status") == "pass"]
    require(passed, "No historical passing optimizer comparator")
    optimizer_path, optimizer = max(passed, key=lambda item: item[0].stat().st_mtime_ns)
    command_receipt(optimizer, "Historical optimizer comparator")
    require(set(optimizer["results"]) == {"release", "sanitize"}, "Historical optimizer build inventory differs")
    require(all(result["status"] == "pass" and result["exact_trace_cases"] == 720 and result["allocation_failure_cases"] == 156
                for result in optimizer["results"].values()), "Optimizer trace/interruption coverage differs")
    require(optimizer["source_sha256"]["candidate.cpp"] == build["variants"]["p12"]["source"]["candidate_sha256"], "Optimizer comparator used another source")
    p11 = build["variants"]["p11"]["verification"]
    require(p11["status"] == "passed" and p11["checks"] == 4053, "Historical canonical-Newick verifier coverage differs")
    delivery = read(history / "delivery/result.json")
    command_receipt(delivery, "Historical 3d-plus-four delivery")
    for row in delivery["commands"]:
        for stream in ("stdout", "stderr"):
            path = history / "delivery" / (row["name"] + "." + stream + ".log")
            require(sha(path) == row[stream + "_sha256"], "Historical delivery command log changed")
    checks = {"screening_baseline": ctest(history / "baseline-ctest.log", 55)}
    for stage, total in (("native", 56), ("reference", 69), ("safety", 56)):
        require(any(row["name"] == stage + "-ctest" for row in delivery["commands"]), "Historical delivery stage was not executed")
        checks[stage] = ctest(history / "delivery" / (stage + "-ctest.stdout.log"), total)
    require(any(row["name"] == "installed-version-contract" for row in delivery["commands"]), "Historical installed contract missing")
    for target in ("aioi_core", "aioi_beagle", "aioi_beagle_cpu"):
        flags = delivery["sanitizer_flags"][target]
        path = history / "final-sanitize/CMakeFiles" / (target + ".dir") / "flags.make"
        require(sha(path) == flags["sha256"] and path.read_text() == flags["text"]
                and "-DNDEBUG" not in flags["text"] and "-O1" in flags["text"] and "-fsanitize=address,undefined" in flags["text"],
                "Historical sanitizer flags do not retain O1/assertions/instrumentation")
    source_manifest_path = history / "delivery/source-manifest.json"
    require(sha(source_manifest_path) == delivery["source_manifest_sha256"], "Historical tested source inventory changed")
    source_manifest = read(source_manifest_path)
    require(all(sha(old_repo / path) == record["sha256"] for path, record in source_manifest.items()), "Historical tested source bytes changed")
    publication = read(history / "publication-base.json")
    require(publication["sha"] == "3d825c9b5753b2a47c93d69879f5966c7b5d1ee8", "Historical integration base differs")
    before = read(history / "integration/baseline-receipt.json")
    pairs = read(history / "integration/pairs-receipt.json")
    command_receipt(before, "Historical refreshed baseline")
    command_receipt(pairs, "Historical integrated kernel panel")
    require(before["base"] == pairs["base"] == publication["sha"] and before["publication_base_sha256"] == sha(history / "publication-base.json"),
            "Historical integration publication binding differs")
    require(set(pairs["selected_proposals"]) == set(OLD) and pairs["expected_cells"] == 23, "Historical integrated proposal inventory differs")
    for field in ("source_manifest", "source_archive", "compiler"):
        checked_artifact(before[field])
    for saved in before["artifacts"].values():
        checked_artifact(saved)
    for receipt in (before, pairs):
        for row in receipt["commands"]:
            checked_artifact(row["stdout"])
            checked_artifact(row["stderr"])
    for field in ("baseline_receipt", "delivery_receipt", "source_manifest", "final_source_manifest", "baseline_flags", "compiler",
                  "measurement_plan", "measurement_summary", "independent_audit_file"):
        checked_artifact(pairs[field])
    require(pairs["final_source_manifest"]["sha256"] == delivery["source_manifest_sha256"], "Historical integration did not use the historical checked source")
    require(pairs["source_manifest"]["sha256"] == before["source_manifest"]["sha256"]
            and pairs["baseline_receipt"]["sha256"] == sha(history / "integration/baseline-receipt.json")
            and pairs["delivery_receipt"]["sha256"] == sha(history / "delivery/result.json"), "Historical receipt bindings differ")
    require(pairs["headers_sha256"] == {name.removeprefix("include/"): digest for name, digest in read(history / "integration/baseline-source-manifest.json").items() if name.startswith("include/")}
            == {name.removeprefix("include/"): saved["sha256"] for name, saved in source_manifest.items() if name.startswith("include/")},
            "Historical integration header inventory differs")
    require(set(pairs["binaries"]) == {variant + "/" + name for variant in ("baseline", "candidate")
                                       for name in ("kernel", "kernel-timing", "sequence_kernel", "sequence_kernel-timing")},
            "Historical integrated harness inventory differs")
    for name, binary in pairs["binaries"].items():
        checked_artifact(binary)
        checked_artifact(binary["core_library"])
        variant = name.split("/")[0]
        library = (history / "integration/baseline-build" if variant == "baseline" else history / "final-release") / "libaioi_core.a"
        require(binary["core_library"]["path"] == str(library), "Historical harness linked another core library")
    integrated = series(history, "integrated", 23)
    integrated_audit = read(history / "measurement-audit-integrated.json")
    require(integrated_audit["status"] == "pass" and integrated_audit["series"] == ["integrated"]
            and integrated_audit["checks"] == dict(complete_cells=23, timed_process_records=368, exact_allocation_probe_pairs=23),
            "Historical integrated independent audit denominator differs")
    require(pairs["independent_audit"] == integrated_audit, "Historical integration receipt/audit differ")
    require({key(item) for item in integrated["cells"]} == {k for k in first if k[0] in OLD}, "Historical integrated workload conditions differ")
    native_log = next(row["stdout"]["path"] for row in before["commands"] if row["name"] == "ctest")
    checks["integration_baseline"] = ctest(native_log, 56)
    old_workflows = {"inference": pending_workflow(history, "inference-pairs", 80), "five_method": pending_workflow(history, "five", 560)}
    initial_regressions = [dict(proposal=item["cell"]["proposal"], condition=item["cell"]["args"], wall=item["median_wall_ratio"], cpu=item["median_cpu_ratio"],
                                faster_pairs=item["improving_pairs"], confirmation_wall=second.get(key(item), {}).get("median_wall_ratio"), raw_directory=item["raw_directory"])
                           for item in initial["cells"] if item["median_wall_ratio"] > 1.03]
    preparation_failures = [dict(record=artifact(path), status=read(path)["status"], error=read(path).get("error"), scope="input setup only; no scientific inference commands")
                            for path in sorted(history.glob("delivery-prepare-*/copy-record.json"))]
    current_version = re.search(r'AIOI_SOFTWARE_VERSION="([^"]+)"', (ROOT / "CMakeLists.txt").read_text()).group(1)
    pending = dict(status="pending", new_proposals=list(NEW), upstream_already_applied=["p10"], joint_base="0ac8c26",
                   version_observed_at_readout=current_version,
                   checks={scope: "pending" for scope in ("actual_shared_17_cell_kernel_panel", "native_CTest", "reference_CTest", "sanitizers", "installed_contracts", "completed_inference_controls", "five_method_refresh")},
                   limitation="No historical check is certification of the current joint candidate. Its shared pipeline must provide separate source/binary identities and results.")
    raw_names = ("baseline.json", "build.json", "selection.json", "baseline-source-manifest.json", "initial/plan.json", "initial/summary.json", "confirmation/plan.json", "confirmation/summary.json",
                 "measurement-audit-initial-confirmation.json", "publication-base.json", "delivery/result.json", "delivery/source-manifest.json",
                 "integration/baseline-receipt.json", "integration/pairs-receipt.json", "integrated/plan.json", "integrated/summary.json", "measurement-audit-integrated.json")
    evidence = dict(schema="aioi-performance-12-historical-screening-1", generated_utc=datetime.now(timezone.utc).isoformat(), writer=artifact(Path(__file__)),
                    historical_root=str(history), current_output_root=str(OUT), scope="Historical evidence only; current joint-source checks pending",
                    old_screening=dict(base=baseline["base"], version="0.1.6-dev", baseline=baseline, build=build, assessments=assessments,
                                       selection=selection, initial=initial, confirmation=confirmation, independent_audit=screening_audit, gates=gates,
                                       initial_regressions_above_3_percent=initial_regressions,
                                       confirmation_conditions_not_scheduled=[list(k) for k in first if k not in second]),
                    optimizer=dict(record=artifact(optimizer_path), result=optimizer, attempts=[dict(record=artifact(path), status=value["status"]) for path, value in attempts]),
                    p11_verifier=p11, historical_delivery=dict(receipt=delivery, ctest=checks, source_files=len(source_manifest), source_manifest=artifact(source_manifest_path)),
                    old_integration=dict(publication=publication, baseline=before, pairs=pairs, measurements=integrated, independent_audit=integrated_audit,
                                         measured_pairs=161, timed_and_warmup_processes=368, allocation_probe_pairs=23,
                                         regressions_above_3_percent=[label(item) for item in integrated["cells"] if item["median_wall_ratio"] > 1.03]),
                    superseded_historical_workflows=old_workflows, preparation_failures=preparation_failures, current_joint_candidate=pending,
                    raw_records=[artifact(history / name) for name in raw_names])

    lines = ["# Twelve runtime proposals: historical screening and integration", "", "2026-10-25. **This report records historical sources and binaries. Common final checks for the current joint candidate are pending.**", "",
             "The current addition selects **P02/P11/P12**. **P10 is already upstream in `0ac8c26`** and is not counted as a new change. Twelve separate agents assessed the original proposals. The original `2814e62` / 0.1.6-dev screening (37 initial and 31 confirmation conditions) and superseded `3d825c9` plus four-change integration (23 conditions) remain separate. Matching version strings do not make their source/binary identities the same as the current joint candidate.", "",
             "Historical raw evidence remains at the original absolute path `" + str(history) + "`; links below deliberately retain that location. Current `OUT` is `" + str(OUT) + "`. No historical native, reference, sanitizer or inference result is presented as certification of the new shared source.", "",
             "## All twelve assessments", "", "| # | Proposal | Historical decision / current disposition | Reason and tradeoff |", "|---|---|---|---|"]
    for proposal, title in PROPOSALS.items():
        decision = selection["decisions"][proposal]
        disposition = "selected for joint candidate; final checks pending" if proposal in NEW else "already upstream; no new patch" if proposal == "p10" else decision["status"]
        lines.append("| [%s](%s/report.md) | %s | %s / %s | %s |" %
                     (proposal, proposal, title, decision["status"], disposition, plain(TRADEOFFS[proposal])))
    lines += ["", "## Original 0.1.6-dev screening", "",
              "Each cell has one warmup pair and seven alternating measured pairs. Ratios are medians of candidate/baseline inner wall or CPU ratios; lower is faster. Full outputs and work match. C++ `new` counts come from separate untimed probes; direct C `malloc` and RSS savings are not measured by that counter. Counter-free timing binaries omit the replacement allocator.", "",
              "| Condition | Initial wall / CPU; faster pairs | Confirmation wall / CPU; faster pairs | Untimed allocations: initial; confirmation |", "|---|---:|---:|---|"]
    for item in initial["cells"]:
        again = second.get(key(item))
        alloc = item["allocations"]
        confirm_text = "not scheduled" if again is None else "%s / %s; %d/7" % (number(again["median_wall_ratio"]), number(again["median_cpu_ratio"]), again["improving_pairs"])
        confirm_alloc = "not scheduled" if again is None else "%s → %s" % (again["allocations"]["before"], again["allocations"]["after"])
        lines.append("| %s | %s / %s; %d/7 | %s | %s → %s; %s / %s op |" %
                     (plain(label(item)), number(item["median_wall_ratio"]), number(item["median_cpu_ratio"]), item["improving_pairs"], confirm_text,
                      alloc["before"], alloc["after"], confirm_alloc, alloc["operations"]))
    lines += ["", "The four historical selections require a benefit in the **same condition in both series**: at least 6/7 faster pairs and either ≥5% median wall reduction or fewer C++ allocation requests with a median below one. Every confirmation condition for each selected proposal stays at or below the 1.03 regression ceiling. P10's historical result is retained as evidence of prior work, not a new current contribution.", ""]
    for proposal in OLD:
        lines.append("- %s qualifying paired conditions: %s." % (proposal, "; ".join(" ".join(args) for args in gates[proposal]["same_condition_benefit"])))
    lines += ["", "The independent screening audit passes **68 cells / 1,088 timed-and-warmup process records / 68 exact allocation-probe pairs**. Six rejected-candidate conditions were intentionally excluded from confirmation; five static proposals were never timed. Those decisions do not create silently missing scheduled processes.", "",
              "### Retained initial regressions", "", "| Condition | Initial wall / CPU; faster pairs | Confirmation wall |", "|---|---:|---:|"]
    for item in initial_regressions:
        lines.append("| %s / %s | %s / %s; %d/7 | %s |" % (item["proposal"], plain(" ".join(item["condition"])), number(item["wall"]), number(item["cpu"]), item["faster_pairs"], number(item["confirmation_wall"])))
    if not initial_regressions:
        lines.append("| None | — | — |")
    lines += ["", "Initial regressions are retained even when longer confirmation later improves. Historical scope is affected kernels, not a general multiplier for completed ML inference. P02 applies only to the opt-in cached shared-root path at ≥1000 taxa.", "",
              "## Historical 3d825c9 plus four-change integration", "",
              "This separate, now superseded source preserved the certified sequence candidate frontiers from `%s` and combined P02/P10/P11/P12. Its delivery-checked binary is %s, SHA-256 `%s`, under the old worktree. It is **not** the current joint source based on `0ac8c26` plus three new proposals." %
              (publication["sha"], delivery["expected_version"], pairs["input_builds"]["candidate"][str(history / "final-release/aioi")]["sha256"]), "",
              "Its completed independent kernel audit covers **23 conditions / 161 measured pairs / 368 timed-and-warmup process records / 23 allocation-probe pairs**. Full fingerprints and work match. Proposal IDs label workload families; the candidate here contains all four changes.", "",
              "| Historical combined condition | Wall / CPU ratio | Faster pairs | Untimed allocations before → after |", "|---|---:|---:|---:|"]
    for item in integrated["cells"]:
        allocation = item["allocations"]
        lines.append("| %s | %s / %s | %d/7 | %s → %s / %s op |" % (plain(label(item)), number(item["median_wall_ratio"]), number(item["median_cpu_ratio"]),
                     item["improving_pairs"], allocation["before"], allocation["after"], allocation["operations"]))
    lines += ["", "All observed integrated ratios, including any above 1.03, remain in the table and evidence. They are not pooled with the old single-proposal screening or future shared-source timings.", "",
              "## Historical correctness checks", "", "| Historical source / scope | Actual result |", "|---|---|"]
    for stage, title in (("screening_baseline", "2814e62 screening baseline native"), ("integration_baseline", "3d825c9 refreshed baseline native"),
                         ("native", "3d825c9 plus four proposals: native Release"), ("reference", "Same historical source: Release references"), ("safety", "Same historical source: ASan + UBSan")):
        value = checks[stage]
        lines.append("| %s | %d/%d pass; [raw log](%s) |" % (title, value["passed"], value["total"], value["log"]["path"]))
    lines += ["| Same historical source: installed executable | Version/JSON/history/document/trace contracts pass |",
              "| Historical P11 verifier | 4,053 exact-content/ownership/fault checks pass |",
              "| Historical P12 Release comparator | 720 exact observable traces; 156 interruption/retry cases pass |",
              "| Historical P12 ASan/UBSan comparator | 720 exact observable traces; 156 interruption/retry cases pass |", "",
              "Historical sanitizers use Debug **-O1 -g**, assertions enabled, with core and pinned BEAGLE instrumentation. macOS leak detection is off. Optimizer equality is checked within each build; the different Release/sanitizer digests are not a cross-build equivalence claim. Native builds have no Python dependency; mathematical references remain development-only.", "",
              "Historical tested source inventory: **%d files**, SHA-256 `%s`. All historical logs, source, binary and library identities stay in [evidence.json](evidence.json)." % (len(source_manifest), delivery["source_manifest_sha256"]), "",
              "## Superseded and pending work", "", "| Workflow | Disposition | Actual rows / planned slots |", "|---|---|---:|"]
    for name, value in old_workflows.items():
        lines.append("| Old %s | %s / superseded; %d planned slots missing | %d / %d |" %
                     (name, value["status"], value["planned_missing_slots"], value["observed_rows"], value["planned_slots"]))
    lines += ["", "These missing slots belong to an unstarted superseded historical workflow; they are not completed final runs, zero-error results or failed measurements. Current shared-source native/reference/sanitizer/install, completed-inference controls and the full GeneRax DL/DTL plus aioi DL/DTL/DTLX refresh are **pending** here. The accuracy coordinator must report them once against its actual final source and binary before publication.", "",
              "The current P02/P11/P12 shared-library kernel panel has 17 intended conditions and a separate helper/receipt. P10 is already upstream. No future shared result is inferred from historical check counts or matching version text.", "",
              "## Historical outcome inventory", "",
              "Counts are success / partial / timeout / failed / missing / unrun / other. These denominators concern the listed historical scheduled processes, not the unstarted superseded inference/five-method slots above.", "",
              "| Scope | Outcomes |", "|---|---|"]
    for name, value in (("Initial screening", initial), ("Confirmation screening", confirmation), ("Old four-change integration", integrated)):
        for category, outcome in value["process_statuses"].items():
            lines.append("| %s %s | %s |" % (name, category.replace("_", " "), count_text(outcome)))
    lines += ["", "The original input-preparation failure was preserved before inference; it does not contribute a scientific success row. Its receipt/error and absolute evidence path remain recorded in the evidence.", "",
              "All historical timings use the shared M2 Max / Clang 21 host, a shared execution lock, one worker and no overlapping study builds/tests/audits. Unrelated user/OS work and a long-running inference can contribute noise. Historical sources, failures, initially regressing cells and the original specification bundle are retained.", ""]
    docs = ROOT / "docs/performance_12_20261025"
    # No implementation-status/five-method publication blocks are written here.
    docs.mkdir(parents=True, exist_ok=True)
    (docs / "report.md").write_text("\n".join(lines))
    (docs / "evidence.json").write_text(json.dumps(evidence, indent=2, allow_nan=False) + "\n")
    print(json.dumps(dict(status="historical-evidence-verified", historical_root=str(history), report=str(docs / "report.md"),
                          new_proposals=list(NEW), upstream_proposals=["p10"], common_final_checks="pending")))


if __name__ == "__main__":
    main()
