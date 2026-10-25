#!/usr/bin/env python3
"""Render the completed twelve-proposal evidence; never run unfinished stages.

The coordinator supplies OUT/selection.json with `selected` (proposal IDs) and
`decisions` (all twelve IDs mapped to status/reason objects). This program reads
and validates final receipts before changing any documentation. Raw experiments
and historical documentation blocks are preserved. It performs no workloads.
"""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shlex
import statistics

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "benchmarks/results/performance-12-20261025"
DOCS = ROOT / "docs/performance_12_20261025"
METHODS = ("GeneRax_DL", "GeneRax_DTL", "aioi_DL", "aioi_DTL", "aioi_DTLX")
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
STATUS_KEYS = ("success", "partial", "timeout", "failed", "missing", "unrun", "other")
BEGIN = "<!-- BEGIN PERFORMANCE12 20261025 -->"
END = "<!-- END PERFORMANCE12 20261025 -->"


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def file_record(path):
    path = Path(path)
    return dict(path=str(path), sha256=sha(path), bytes=path.stat().st_size)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def number(value, precision=4):
    return "—" if value is None else format(value, ".%df" % precision)


def plain(value):
    return str(value).replace("|", "\\|").replace("\n", " ")


def statuses(values):
    counts = Counter(values)
    result = {key: counts.pop(key, 0) for key in STATUS_KEYS[:-1]}
    result["other"] = sum(counts.values())
    return result


def status_text(counts):
    return " / ".join(str(counts.get(key, 0)) for key in STATUS_KEYS)


def cell_key(item):
    cell = item["cell"]
    return (cell["proposal"], cell["kernel"], tuple(cell["args"]))


def cell_label(item):
    return " ".join(item["cell"]["args"])


def checked_commands(record, scope):
    require(record.get("status") == "pass", scope + " has not passed")
    require(record.get("commands"), scope + " contains no executed commands")
    require(all(row.get("exit_code") == 0 for row in record["commands"]), scope + " retains a failing required command")


def ctest_counts(path):
    text = Path(path).read_text()
    matches = re.findall(r"(\d+)% tests passed, (\d+) tests failed out of (\d+)", text)
    require(matches, "No CTest completion summary: " + str(path))
    percent, failed, total = map(int, matches[-1])
    require(percent == 100 and failed == 0 and total > 0, "CTest did not pass: " + str(path))
    return dict(passed=total - failed, total=total, failed=failed, log=file_record(path))


def measurement_series(name):
    directory = OUT / name
    plan = read(directory / "plan.json")
    summary = read(directory / "summary.json")
    require(len(summary) == len(plan["cells"]), name + " has unfinished cells")
    require(plan["repetitions"] == 7 and plan["warmup_pairs"] == 1, name + " changed the paired protocol")
    require({item["cell"]["id"] for item in summary} == {cell["id"] for cell in plan["cells"]}, name + " cell inventory differs")
    counts = dict(timed_and_warmup=[], allocation=[], calibration=[])
    normalized = []
    for item in summary:
        cell = item["cell"]
        folder = directory / cell["id"]
        require(cell == next(row for row in plan["cells"] if row["id"] == cell["id"]), name + " altered a planned cell")
        rows = read(folder / "rows.json")
        require(len(rows) == 16 and len({(r["repetition"], r["variant"]) for r in rows}) == 16, name + " has missing paired processes")
        require(item["exact"] and not item["failures"] and len(item["pairs"]) == 7, name + " numerical/work gate failed")
        require(all(r["exit_code"] == 0 for r in rows), name + " timed process failed")
        require(all(r["binary_sha256"] == sha(r["command"][0]) for r in rows), name + " executable changed")
        require(item["median_wall_ratio"] == statistics.median(row["wall"] for row in item["pairs"]), "Incorrect wall median")
        require(item["median_cpu_ratio"] == statistics.median(row["cpu"] for row in item["pairs"]), "Incorrect CPU median")
        require(item["improving_pairs"] == sum(row["wall"] < 1 for row in item["pairs"]), "Incorrect improving-pair count")
        probes = item["probes"]
        require(set(probes) == {"baseline", cell["proposal"]}, name + " probe inventory differs")
        require(all(p["exit_code"] == 0 for p in probes.values()), name + " allocation probe failed")
        before, after = [probes[v]["result"] for v in ("baseline", cell["proposal"])]
        for field in ("correctness_fingerprint", "input_sha256", "operations_per_loop", "callbacks_per_loop", "result", "output_bytes"):
            require(before.get(field) == after.get(field), name + " probe output differs: " + field)
        calibration = read(folder / "calibration-baseline.json")
        require(calibration["exit_code"] == 0, name + " calibration failed")
        for key, records in (("timed_and_warmup", rows), ("allocation", probes.values()), ("calibration", [calibration])):
            counts[key].extend("success" if row["exit_code"] == 0 else "timeout" if row["exit_code"] == "timeout" else "failed" for row in records)
        copy = dict(item)
        copy["raw_directory"] = str(folder)
        copy["raw_rows"] = file_record(folder / "rows.json")
        copy["allocation_counts"] = dict(before=before["allocation_count"], after=after["allocation_count"],
                                         before_bytes=before["allocation_bytes"], after_bytes=after["allocation_bytes"],
                                         operations=before.get("allocation_probe_operations", before["operations_per_loop"]))
        normalized.append(copy)
    return dict(plan=plan, cells=normalized, process_statuses={key: statuses(values) for key, values in counts.items()},
                records={"plan": file_record(directory / "plan.json"), "summary": file_record(directory / "summary.json")})


def optimizer_verification(build):
    attempts = []
    for path in sorted((OUT / "optimizer-verification").glob("*/result.json")):
        value = read(path)
        attempts.append(dict(record=file_record(path), receipt=value, mtime_ns=path.stat().st_mtime_ns))
    passed = [item for item in attempts if item["receipt"].get("status") == "pass"]
    require(passed, "No passing optimizer verification receipt")
    latest = max(passed, key=lambda item: item["mtime_ns"])
    record = latest["receipt"]
    checked_commands(record, "Optimizer exact-trace verification")
    require(set(record["results"]) == {"release", "sanitize"}, "Optimizer verification build inventory differs")
    for result in record["results"].values():
        require(result["status"] == "pass" and result["exact_trace_cases"] > 0 and result["allocation_failure_cases"] > 0,
                "Optimizer verification lacks trace/failure coverage")
    require(record["source_sha256"]["candidate.cpp"] == build["variants"]["p12"]["source"]["candidate_sha256"],
            "Optimizer verifier did not test this candidate source")
    return dict(latest_pass=latest, all_attempts=attempts)


def verify_artifact(record, label):
    path = Path(record["path"])
    require(path.is_file() and sha(path) == record["sha256"], "Changed/missing " + label + ": " + str(path))
    if "bytes" in record:
        require(path.stat().st_size == record["bytes"], "Changed artifact size: " + str(path))


def integrated_verification(selected, initial_by_key, delivery):
    """Check the refreshed publication baseline and actual combined build."""
    directory = OUT / "integration"
    publication = read(OUT / "publication-base.json")
    require(re.fullmatch(r"[0-9a-f]{40}", publication["sha"]), "Publication base is not a fixed commit SHA")
    require("frontier" in publication.get("retained", "").lower(), "Publication metadata does not record retained upstream candidate frontiers")
    before = read(directory / "baseline-receipt.json")
    pairs = read(directory / "pairs-receipt.json")
    checked_commands(before, "Refreshed publication baseline")
    checked_commands(pairs, "Combined publication-baseline kernel panel")
    require(before["base"] == pairs["base"] == publication["sha"], "Integrated comparison changed the publication base")
    require(before["publication_base_sha256"] == sha(OUT / "publication-base.json"), "Publication-base receipt changed")
    require(set(selected) == {"p02", "p10", "p11", "p12"} == set(pairs["selected_proposals"]), "Integrated selected-proposal inventory differs")
    require(pairs["expected_cells"] == 23, "Integrated planned denominator differs")
    for receipt in (before, pairs):
        for command in receipt["commands"]:
            verify_artifact(command["stdout"], "integration stdout log")
            verify_artifact(command["stderr"], "integration stderr log")
    for artifact in before["artifacts"].values():
        verify_artifact(artifact, "refreshed baseline build artifact")
    for name in ("source_manifest", "source_archive", "compiler"):
        verify_artifact(before[name], "baseline " + name)
    require(before["binary_sha256"] == sha(directory / "baseline-build/aioi"), "Publication baseline binary changed")
    manifest = read(directory / "baseline-source-manifest.json")
    require(len(manifest) == before["source_files"], "Publication baseline source denominator differs")
    require(before["source_manifest"]["path"] == str(directory / "baseline-source-manifest.json"), "Unexpected baseline source inventory")
    source = directory / "source-baseline"
    require(all(sha(source / name) == digest for name, digest in manifest.items()), "Frozen publication source changed")
    baseline_version = re.search(r'AIOI_SOFTWARE_VERSION="([^"]+)"', (source / "CMakeLists.txt").read_text()).group(1)
    require(baseline_version == publication["version"], "Publication version disagrees with its frozen source")
    headers = {name.removeprefix("include/"): digest for name, digest in manifest.items() if name.startswith("include/")}
    current_headers = {str(path.relative_to(ROOT / "include")): sha(path) for path in sorted((ROOT / "include").rglob("*")) if path.is_file()}
    require(headers == current_headers == pairs["headers_sha256"], "Baseline and candidate headers are not byte-identical")
    require(before["compiler"]["sha256"] == pairs["compiler"]["sha256"], "Integrated compiler identities differ")
    for name in ("baseline_receipt", "delivery_receipt", "source_manifest", "final_source_manifest", "baseline_flags", "compiler"):
        verify_artifact(pairs[name], "pairs " + name)
    require(pairs["baseline_receipt"]["path"] == str(directory / "baseline-receipt.json")
            and pairs["delivery_receipt"]["path"] == str(OUT / "delivery/result.json"), "Integrated receipt bindings differ")
    require(pairs["source_manifest"]["sha256"] == before["source_manifest"]["sha256"], "Integrated baseline source identities differ")
    require(pairs["final_source_manifest"]["sha256"] == delivery["source_manifest_sha256"], "Integrated source was not delivery-checked")
    require(set(pairs["input_builds"]) == {"baseline", "candidate"}, "Integrated build inventory differs")
    for inputs in pairs["input_builds"].values():
        for artifact in inputs.values():
            verify_artifact(artifact, "integrated input build artifact")
    flags = {}
    flag_text = Path(pairs["baseline_flags"]["path"]).read_text()
    for name in ("CXX_DEFINES", "CXX_INCLUDES", "CXX_FLAGS"):
        flags[name] = shlex.split(re.search(r"^" + name + r" = (.*)$", flag_text, re.MULTILINE).group(1))
    require(pairs["compile_flags"] == flags["CXX_DEFINES"] + flags["CXX_INCLUDES"] + flags["CXX_FLAGS"], "Integrated harness flags differ from the recorded baseline flags")
    for harness in pairs["harnesses"].values():
        verify_artifact(harness["original"], "original integration harness")
        verify_artifact(harness["snapshot"], "frozen integration harness")
        require(harness["original"]["sha256"] == harness["snapshot"]["sha256"], "Integration harness snapshot differs")
    expected_binaries = {variant + "/" + name for variant in ("baseline", "candidate")
                         for name in ("kernel", "kernel-timing", "sequence_kernel", "sequence_kernel-timing")}
    require(set(pairs["binaries"]) == expected_binaries, "Integrated harness binary inventory differs")
    for key, binary in pairs["binaries"].items():
        variant, name = key.split("/")
        verify_artifact(binary, "integrated harness binary")
        verify_artifact(binary["core_library"], "integrated core library")
        expected_library = (directory / "baseline-build" if variant == "baseline" else OUT / "final-release") / "libaioi_core.a"
        require(binary["path"] == str(directory / variant / name) and binary["core_library"]["path"] == str(expected_library),
                "Integrated harness did not link the actual compared library")
        require(binary["allocation_counter"] == (not name.endswith("-timing")), "Integrated allocation/timing binary roles differ")
        require(binary["definitions"] == (["-DAIOI_DISABLE_ALLOCATION_COUNT"] if name.endswith("-timing") else []),
                "Integrated allocation override definitions differ")
    integrated = measurement_series("integrated")
    audit = read(OUT / "measurement-audit-integrated.json")
    require(audit.get("status") == "pass" and audit["series"] == ["integrated"], "Integrated audit has not passed")
    require(len(integrated["cells"]) == 23 and audit["checks"] ==
            dict(complete_cells=23, timed_process_records=368, exact_allocation_probe_pairs=23), "Integrated audit denominator differs")
    integrated_by_key = {cell_key(item): item for item in integrated["cells"]}
    require(set(integrated_by_key) == {key for key in initial_by_key if key[0] in selected}, "Integrated conditions differ from selected screening conditions")
    require(all(item["median_wall_ratio"] <= 1.03 for item in integrated["cells"]), "Combined build retains a representative >3% wall regression")
    benefit_cells = {}
    for proposal in selected:
        benefit_cells[proposal] = [item["cell"]["id"] for item in integrated["cells"]
                                  if item["cell"]["proposal"] == proposal and item["improving_pairs"] >= 6
                                  and (item["median_wall_ratio"] <= .95 or item["allocation_counts"]["after"] < item["allocation_counts"]["before"])]
        require(benefit_cells[proposal], "Combined build lacks a >=6/7 repeatable >=5% or allocation benefit: " + proposal)
    for item in integrated["cells"]:
        cell = item["cell"]
        for role, variant in (("baseline", "baseline"), (cell["proposal"], "candidate")):
            require(cell["binaries"][role] == {key: pairs["binaries"][variant + "/" + cell["kernel"] + "-timing"][key] for key in ("path", "sha256")},
                    "Integrated planned executable differs from the frozen compiled harness")
    for name in ("measurement_plan", "measurement_summary", "independent_audit_file"):
        verify_artifact(pairs[name], "integrated " + name)
    require(pairs["independent_audit"] == audit, "Integrated receipt/audit disagree")
    native_command = next(row for row in before["commands"] if row["name"] == "ctest")
    native_counts = ctest_counts(native_command["stdout"]["path"])
    return dict(publication_base=publication, publication_record=file_record(OUT / "publication-base.json"),
                baseline=before, pairs=pairs, source_manifest=dict(files=len(manifest), record=file_record(directory / "baseline-source-manifest.json")),
                headers=dict(files=len(headers), byte_identical=True, sha256=headers), native_ctest=native_counts,
                baseline_version=baseline_version, measurements=integrated, audit=audit, benefit_cells=benefit_cells)


def block_after_heading(path, block):
    """Replace only this study block, or insert it after the first heading."""
    text = path.read_text()
    require(text.startswith("# ") and "\n" in text, "Expected top-level documentation heading")
    if BEGIN in text or END in text:
        require(text.count(BEGIN) == 1 and text.count(END) == 1, "Ambiguous latest documentation block")
        start, end = text.index(BEGIN), text.index(END) + len(END)
        require(start < end, "Malformed latest documentation block")
        return text[:start] + block + text[end:]
    heading, rest = text.split("\n", 1)
    return heading + "\n\n" + block + "\n" + rest


def main():
    # Validate everything and prepare all output strings before writing docs.
    selection = read(OUT / "selection.json")
    selected = selection["selected"]
    decisions = selection["decisions"]
    require(len(selected) == len(set(selected)) and set(selected) <= set(PROPOSALS), "Invalid selected proposal IDs")
    require(set(decisions) == set(PROPOSALS), "All twelve decisions are required")
    require(all(isinstance(item.get("status"), str) and item["status"] and isinstance(item.get("reason"), str) and item["reason"] for item in decisions.values()),
            "Every decision requires a status and reason")
    for proposal in PROPOSALS:
        accepted = decisions[proposal]["status"].lower() in {"selected", "adopted", "accepted"}
        require(accepted == (proposal in selected), "Selection/status mismatch: " + proposal)
    cmake_text = (ROOT / "CMakeLists.txt").read_text()
    version = re.search(r'AIOI_SOFTWARE_VERSION="([^"]+)"', cmake_text).group(1)
    project_version = re.search(r"project\(aioi VERSION ([0-9.]+)", cmake_text).group(1)
    require(version == project_version or version == project_version + "-dev", "CMake software versions disagree")
    baseline, build = read(OUT / "baseline.json"), read(OUT / "build.json")
    checked_commands(baseline, "Baseline")
    checked_commands(build, "Isolated builds")
    screening_cmake = OUT / "baseline-source/CMakeLists.txt"
    require(sha(screening_cmake) == read(OUT / "baseline-source-manifest.json")["CMakeLists.txt"], "Screening baseline version source changed")
    screening_version = re.search(r'AIOI_SOFTWARE_VERSION="([^"]+)"', screening_cmake.read_text()).group(1)
    initial, confirmation = measurement_series("initial"), measurement_series("confirmation")
    require(len(initial["cells"]) == 37 and len(confirmation["cells"]) == 31, "Historical screening panel denominator differs")
    audit = read(OUT / "measurement-audit-initial-confirmation.json")
    require(audit.get("status") == "pass" and audit["series"] == ["initial", "confirmation"], "Both measurement series must pass the independent audit")
    cells = len(initial["cells"]) + len(confirmation["cells"])
    require(audit["checks"]["complete_cells"] == cells and audit["checks"]["timed_process_records"] == cells * 16
            and audit["checks"]["exact_allocation_probe_pairs"] == cells, "Measurement audit denominator differs")
    initial_by_key = {cell_key(item): item for item in initial["cells"]}
    confirmation_by_key = {cell_key(item): item for item in confirmation["cells"]}
    require(len(initial_by_key) == len(initial["cells"]) and len(confirmation_by_key) == len(confirmation["cells"]), "Duplicate kernel conditions")
    require(set(confirmation_by_key) <= set(initial_by_key), "Confirmation is not the same registered conditions")
    require(set(selected) <= {item["cell"]["proposal"] for item in confirmation["cells"]}, "Selected candidate lacks confirmation")
    for proposal in selected:
        require({key for key in initial_by_key if key[0] == proposal} == {key for key in confirmation_by_key if key[0] == proposal},
                "Selected candidate omitted an initial condition: " + proposal)
        final_cells = [item for item in confirmation["cells"] if item["cell"]["proposal"] == proposal]
        require(all(item["median_wall_ratio"] <= 1.03 for item in final_cells),
                "Selected candidate retains a representative confirmation regression: " + proposal)
        def benefit(item):
            allocation = item["allocation_counts"]
            return item["improving_pairs"] >= 6 and (item["median_wall_ratio"] <= .95 or
                (allocation["after"] < allocation["before"] and item["median_wall_ratio"] < 1))
        require(any(benefit(item) and benefit(initial_by_key[cell_key(item)]) for item in final_cells),
                "Selected candidate lacks a repeatable same-condition benefit: " + proposal)
    optimizer = optimizer_verification(build)
    require(optimizer["latest_pass"]["receipt"]["source_sha256"]["candidate.cpp"] == sha(ROOT / "src/search/optimize.cpp"),
            "Final integrated optimizer differs from the exact-trace-tested candidate")
    require(build["variants"]["p11"]["verification"]["status"] == "passed", "Canonical-Newick verifier has not passed")
    prepare = read(OUT / "delivery-prepare/copy-record.json")
    require(prepare["status"] == "pass" and prepare["datasets"] == 112 and prepare["families"] == 20 and prepare["scheduled_rows"] == 560,
            "Standing input preparation is incomplete")
    preparation_failures = []
    for path in sorted(OUT.glob("delivery-prepare-*/copy-record.json")):
        record = read(path)
        preparation_failures.append(dict(record=file_record(path), status=record["status"], error=record.get("error"),
                                         copied_sources=[{k: v for k, v in row.items() if k != "files"} for row in record.get("sources", [])],
                                         preserved_inventory=[file_record(p) for p in sorted(path.parent.glob("*.json"))],
                                         scientific_inference_commands_started=0, scope="input preparation only; no scientific execution rows"))
    delivery, five_delivery = read(OUT / "delivery/result.json"), read(OUT / "delivery-five/result.json")
    checked_commands(delivery, "Final native/reference/safety delivery")
    checked_commands(five_delivery, "Final five-method run/audit")
    require(delivery["expected_version"] == version and five_delivery["expected_version"] == version, "Final receipts use another version")
    final_binary = OUT / "final-release/aioi"
    final_hash = sha(final_binary)
    require(delivery["binaries"][str(final_binary)]["sha256"] == final_hash == five_delivery["binary_sha256"], "Final binary identity differs")
    source_manifest = read(OUT / "delivery/source-manifest.json")
    require(sha(OUT / "delivery/source-manifest.json") == delivery["source_manifest_sha256"] == five_delivery["source_manifest_sha256"],
            "Final delivery and inference used different source inventories")
    for path, metadata in source_manifest.items():
        require(sha(ROOT / path) == metadata["sha256"], "Final source changed: " + path)
    checks = {"baseline_native": ctest_counts(OUT / "baseline-ctest.log")}
    for stage in ("native", "reference", "safety"):
        require(any(row["name"] == stage + "-ctest" for row in delivery["commands"]), "Required CTest stage missing")
        checks[stage] = ctest_counts(OUT / "delivery" / (stage + "-ctest.stdout.log"))
    require(any(row["name"] == "installed-version-contract" for row in delivery["commands"]), "Installed JSON/history/trace version contract missing")
    integration = integrated_verification(selected, initial_by_key, delivery)
    checks["publication_baseline_native"] = integration["native_ctest"]
    publication = integration["publication_base"]
    five = read(OUT / "five/summary.json")
    five_rows, five_protocol = read(OUT / "five/results.json"), read(OUT / "five/protocol.json")
    require(five["datasets"] == 112 and five["families"] == 20 and len(five_rows) == 560, "Five-method final denominator differs")
    require(len(five_protocol["datasets"]) == 112 and len({row["family"] for row in five_protocol["datasets"]}) == 20, "Five-method protocol denominator differs")
    require({row["method"] for row in five["methods"]} == set(METHODS), "Five-method summary excludes a method")
    require(len({(r["dataset"], r["method"], r["repetition"]) for r in five_rows}) == 560, "Duplicate/missing five-method slots")
    require(len({r["key"] for r in five_rows}) == 560, "Five-method execution keys are not distinct")
    require(all(not r["reused"] for r in five_rows), "This fresh timing epoch imported/reused rows")
    require(five_delivery["datasets"] == 112 and five_delivery["families"] == 20 and five_delivery["scheduled_rows"] == 560,
            "Five-method delivery denominator differs")
    five_status = statuses(r["status"] for r in five_rows)
    independent = five_delivery["independent_audit"]
    require(independent.get("status") == "verified" and independent["rows"] == 560 and independent["datasets"] == 112 and independent["checks"]["complete_cache_inventories"] == 560,
            "Independent five-method output inventory audit is incomplete")
    method_rows = {row["method"]: row for row in five["methods"]}
    for method in METHODS:
        actual = [row for row in five_rows if row["method"] == method]
        require(len(actual) == 112 and method_rows[method]["runs"] == 112, "Method denominator differs: " + method)
        require(Counter(row["status"] for row in actual) == Counter(method_rows[method]["statuses"]), "Method statuses differ")
    inference, inference_rows = read(OUT / "inference-pairs/summary.json"), read(OUT / "inference-pairs/rows.json")
    inference_protocol = read(OUT / "inference-pairs/protocol.json")
    require(inference_protocol["repetitions"] == 7 and inference_protocol["warmup_pairs"] == 1, "Completed-inference control protocol differs")
    require(len(inference) == len(inference_protocol["cells"]) == 5 and len(inference_rows) == 80, "Completed-inference controls are unfinished")
    require(len({(r["cell"], r["repetition"], r["variant"]) for r in inference_rows}) == len(inference_rows), "Duplicate inference controls")
    require(all(r["status"] == "success" for r in inference_rows), "Incomplete inference controls retained; cannot publish a passing readout")
    require(all(not item["differences"] and len(item["paired_wall_ratios"]) == 7 for item in inference), "Exact completed-inference work gate failed")
    require(inference_protocol["engines"]["candidate"]["path"] == str(final_binary), "Inference controls used another candidate executable")
    require(inference_protocol["engines"]["candidate"]["executable_sha256"] == final_hash, "Inference controls used another candidate binary identity")
    require(inference_protocol["baseline_commit"] == publication["sha"], "Completed-inference baseline commit differs from publication")
    require(inference_protocol["engines"]["baseline"]["path"] == str(OUT / "integration/baseline-build/aioi")
            and inference_protocol["engines"]["baseline"]["executable_sha256"] == integration["baseline"]["binary_sha256"],
            "Completed-inference controls used the old screening binary instead of the refreshed publication baseline")
    inference_status = statuses(r["status"] for r in inference_rows)
    regressions = [dict(proposal=item["cell"]["proposal"], condition=cell_label(item), median_wall_ratio=item["median_wall_ratio"],
                        median_cpu_ratio=item["median_cpu_ratio"], improving_pairs=item["improving_pairs"],
                        confirmation_wall_ratio=confirmation_by_key.get(cell_key(item), {}).get("median_wall_ratio"), raw_directory=item["raw_directory"])
                   for item in initial["cells"] if item["median_wall_ratio"] > 1.03]
    raw_records = [OUT / name for name in ("selection.json", "baseline.json", "build.json", "baseline-source-manifest.json", "publication-base.json",
                   "measurement-audit-initial-confirmation.json", "delivery-prepare/copy-record.json", "delivery/result.json",
                   "delivery/source-manifest.json", "delivery-five/result.json", "five/protocol.json", "five/results.json",
                   "five/summary.json", "inference-pairs/protocol.json", "inference-pairs/rows.json", "inference-pairs/summary.json",
                   "integration/baseline-receipt.json", "integration/pairs-receipt.json", "integration/baseline-source-manifest.json",
                   "integrated/plan.json", "integrated/summary.json", "measurement-audit-integrated.json")]
    evidence = dict(schema="aioi-performance-12-evidence-1", generated_utc=datetime.now(timezone.utc).isoformat(),
                    readout_source=file_record(Path(__file__)), version=version, project_version=project_version,
                    baseline=baseline, build=build, selection=selection, initial=initial, confirmation=confirmation,
                    screening_scope=dict(base=baseline["base"], version=screening_version, initial_cells=len(initial["cells"]),
                                         confirmation_cells=len(confirmation["cells"]), purpose="Historical individual-proposal screening, distinct from the refreshed combined panel"),
                    integration=integration, publication_base=publication,
                    initial_regressions_above_3_percent=regressions, measurement_audit=audit, optimizer_verification=optimizer,
                    preparation=prepare, preparation_failed_attempts=preparation_failures, delivery=delivery, ctest=checks,
                    final_binary=file_record(final_binary), final_source_manifest=dict(files=len(source_manifest), record=file_record(OUT / "delivery/source-manifest.json")),
                    five_method=dict(summary=five, protocol=five_protocol, rows=five_rows, statuses=five_status, delivery=five_delivery,
                                     execution_slots=[{k: r.get(k) for k in ("dataset", "family", "method", "repetition", "key", "status", "reused")} for r in five_rows]),
                    completed_inference=dict(summary=inference, protocol=inference_protocol, statuses=inference_status,
                                             processes=len(inference_rows), measured_pairs=7 * len(inference), warmup_pairs=len(inference)),
                    raw_records=[file_record(path) for path in raw_records],
                    limits=dict(kernel="Affected kernels only; no general whole-inference speedup claim", shared_host=True,
                                baseline_scopes="Old initial/confirmation screening is separate from the refreshed publication-baseline combined panel and complete-inference controls",
                                background="Unrelated long-running inference remains; local study timings serialize via shared lock",
                                shared_root="P02 applies only to the opt-in cached shared-root path at >=1000 taxa",
                                sanitizer="macOS ASan/UBSan, leak detection off; hosted Linux checks not claimed",
                                five="112 standing inputs / 20 families, all five methods, fresh epoch; 60s wall ceiling and native 500000 evaluation ceiling are distinct",
                                static_unmeasured_proposals=[p for p in PROPOSALS if p not in {item["cell"]["proposal"] for item in initial["cells"]}]))

    lines = ["# Twelve runtime proposals, " + version + " (2026-10-25)", "",
             "Selected: **" + (", ".join(selected) if selected else "none") + "**. Twelve separate subagents assessed the proposals; the coordinator measured promising candidates and retained rejected experiments. The original checkout's unrelated dirty changes remain outside this source.", "",
             "Initial/confirmation screening uses the immutable old `" + baseline["base"] + "` (" + screening_version + ") baseline. Main subsequently advanced to `" + publication["sha"] + "` (" + publication["version"] + "). The final source fast-forwards to that publication base, retains its certified sequence candidate frontiers, and adds the four selected changes as " + version + ". A separate 23-condition panel compares the actual refreshed baseline library with the actual combined final library. Old screening timings are not pooled with this final combined panel.", "",
             "The results below establish affected-kernel benefits. They do not establish a general multiplier for complete ML inference or a new accuracy/model scope.", "",
             "## All twelve decisions", "", "| # | Proposal | Decision | Reason |", "|---|---|---|---|"]
    for proposal, title in PROPOSALS.items():
        item = decisions[proposal]
        lines.append("| [%s](%s/report.md) | %s | %s | %s |" % (proposal, proposal, title, plain(item["status"]), plain(item["reason"])))
    lines += ["", "## Historical individual-candidate screening", "",
              "%d initial and %d confirmation conditions use the old %s baseline and separate single-translation-unit candidate overlays. This section preserves proposal-selection evidence; the final publication comparison appears separately below." % (len(initial["cells"]), len(confirmation["cells"]), screening_version), "",
              "Ratios are candidate/baseline medians of seven paired inner-time ratios; lower is faster. Each series has a warmup pair. CPU medians use the same completed work. The allocation column is a separate untimed C++ `new` probe, baseline → candidate per stated operation; direct C `malloc` is outside that count. Timing binaries omit the counter override.", "",
              "| Candidate / condition | Initial wall / CPU; faster pairs | Confirmation wall / CPU; faster pairs | Allocations before → after |",
              "|---|---:|---:|---:|"]
    for item in initial["cells"]:
        proposal = item["cell"]["proposal"]
        if proposal not in selected:
            continue
        confirmed = confirmation_by_key[cell_key(item)]
        alloc = confirmed["allocation_counts"]
        lines.append("| %s / %s | %s / %s; %d/7 | %s / %s; %d/7 | %s → %s / %s op |" %
                     (proposal, plain(cell_label(item)), number(item["median_wall_ratio"]), number(item["median_cpu_ratio"]), item["improving_pairs"],
                      number(confirmed["median_wall_ratio"]), number(confirmed["median_cpu_ratio"]), confirmed["improving_pairs"], alloc["before"], alloc["after"], alloc["operations"]))
    lines += ["", "All measured candidates, every raw pair, exact fingerprints, timings, allocation bytes, commands and binaries are retained in [evidence.json](evidence.json). Failed/partial/timeout/missing/unrun process counts are explicit below; static rejection is separate from an unrecorded process.", "",
              "### Retained initial regressions", "",
              "Every initial cell above the registered 3% wall-regression threshold remains visible, including cells later superseded by longer confirmation. A later result does not delete the initial observation.", "",
              "| Proposal / condition | Initial wall / CPU; faster pairs | Confirmation wall |", "|---|---:|---:|"]
    for item in regressions:
        lines.append("| %s / %s | %s / %s; %d/7 | %s |" % (item["proposal"], plain(item["condition"]), number(item["median_wall_ratio"]),
                     number(item["median_cpu_ratio"]), item["improving_pairs"], number(item["confirmation_wall_ratio"])))
    if not regressions:
        lines.append("| None | — | — |")
    combined = integration["measurements"]
    lines += ["", "## Final combined panel against refreshed main", "",
              "Publication baseline: `%s` (%s), binary SHA-256 `%s`. Its frozen source inventory contains %d files, its native CTests pass %d/%d, and all %d include files are byte-identical between the baseline and final candidate. The final source preserves the upstream certified sequence candidate frontiers." %
              (publication["sha"], integration["baseline_version"], integration["baseline"]["binary_sha256"], integration["source_manifest"]["files"],
               checks["publication_baseline_native"]["passed"], checks["publication_baseline_native"]["total"], integration["headers"]["files"]), "",
              "Identical frozen harnesses are compiled with the recorded baseline flags and linked to `integration/baseline-build/libaioi_core.a` or the actual delivery-checked `final-release/libaioi_core.a`. The candidate contains all four selected changes. Proposal IDs below label workload families; these are combined-build results, not isolated causal estimates for one patch.", "",
              "All **23 conditions / 161 measured pairs** preserve full fingerprints and work. The independent audit covers **368 timed/warmup process records and 23 allocation-probe pairs**. Every median wall ratio meets the 1.03 regression ceiling (maximum %s). Each selected proposal has at least one condition with ≥6/7 faster pairs and either ≥5%% median wall reduction or fewer C++ allocations. Counter-free timing and separate allocation probes retain their distinct roles." %
              number(max(item["median_wall_ratio"] for item in combined["cells"])), "",
              "| Workload / condition | Combined wall / CPU ratio | Faster pairs | Allocations before → after |", "|---|---:|---:|---:|"]
    for item in combined["cells"]:
        allocation = item["allocation_counts"]
        lines.append("| %s / %s | %s / %s | %d/7 | %s → %s / %s op |" %
                     (item["cell"]["proposal"], plain(cell_label(item)), number(item["median_wall_ratio"]), number(item["median_cpu_ratio"]),
                      item["improving_pairs"], allocation["before"], allocation["after"], allocation["operations"]))
    lines += ["", "Benefit-gate condition IDs: " + "; ".join(proposal + ": " + ", ".join(integration["benefit_cells"][proposal]) for proposal in selected)
              + ". Receipt commands, source/header manifests, library/binary/log hashes and every process status remain in the evidence. This panel does not turn the old screening timings into a new-baseline comparison."]
    lines += ["", "## Correctness and delivery", "", "| Scope | Actual result |", "|---|---|"]
    for key, label in (("baseline_native", "Old screening baseline native Release"), ("publication_baseline_native", "Refreshed publication baseline native Release"), ("native", "Final native Release, references off"),
                       ("reference", "Final Release, development references on"), ("safety", "Final Debug ASan + UBSan, -O1 -g, assertions enabled")):
        entry = checks[key]
        lines.append("| %s | %d/%d CTests pass; raw log `%s` |" % (label, entry["passed"], entry["total"], entry["log"]["path"]))
    opt = optimizer["latest_pass"]["receipt"]["results"]
    lines += ["| Installed executable | Version and JSON/history/document/trace version contracts pass with loader/Python overrides removed |",
              "| Canonical-Newick exact-content/fault verifier | %d checks pass |" % build["variants"]["p11"]["verification"]["checks"],
              "| Optimizer Release / sanitizer comparators | %d / %d exact observable-trace cases; %d / %d allocation-interruption cases pass |" %
              (opt["release"]["exact_trace_cases"], opt["sanitize"]["exact_trace_cases"], opt["release"]["allocation_failure_cases"], opt["sanitize"]["allocation_failure_cases"]),
              "", "Each optimizer comparator checks baseline versus candidate within its own build. A Release-versus-sanitizer trace digest is not a cross-build equivalence assertion. Native builds remain independent of Python; mathematical references are development-only. macOS leak detection is off; hosted Linux checks are not claimed here.", "",
              "Final source inventory: **%d files**, manifest SHA-256 `%s`. Final binary SHA-256 `%s`. Original bundle: **%d files**, original manifest SHA-256 `%s`." %
              (len(source_manifest), delivery["source_manifest_sha256"], final_hash, delivery["original_bundle"]["files"], delivery["original_bundle"]["manifest_sha256"]), "",
              "## Exact completed-inference controls", "",
              "These controls compare refreshed publication main `%s` (%s), `integration/baseline-build/aioi`, against the final %s executable. The old screening binary is not used in this complete-inference panel." %
              (publication["sha"], integration["baseline_version"], version), "",
              "%d/%d processes succeed, including %d warmup pairs; **%d/%d measured pairs preserve scientific records, emitted trees, traces and work counts** after version/runtime/path normalization. These registered JC DL/DTL/DTLX, GTR-DTLX and small AA-DL controls are compatibility checks, distinct from the kernel study and standing accuracy cohort." %
              (inference_status["success"], len(inference_rows), len(inference), 7 * len(inference), 7 * len(inference)), "",
              "| Condition | Median paired wall ratio | Baseline / candidate median CPU s | Baseline / candidate median peak RSS MiB |", "|---|---:|---:|---:|"]
    for item in inference:
        before, after = item["resources"]["baseline"], item["resources"]["candidate"]
        lines.append("| %s | %s | %s / %s | %s / %s |" % (plain(item["cell"]), number(item["median_wall_ratio"]), number(before["cpu_seconds"]), number(after["cpu_seconds"]),
                     number(before["process_peak_rss_bytes"] / 2**20), number(after["process_peak_rss_bytes"] / 2**20)))
    lines += ["", "No general whole-inference speedup is inferred from these limited controls. Resource variation on this shared host is retained.", "",
              "## Fresh standing five-method refresh", "",
              "**112 inputs / 20 independent families / 560 scheduled rows**. All five methods run on each input; selection is by the existing metadata protocol, independent of observed accuracy. Reused/imported timing rows: **0**. Every row key and output inventory passes the independent audit. Common all-five output pairs: **%d/112**; all-five-success pairs: **%d/112**." % (five["common_pairs"], five["complete_pairs"]), "",
              "RF and resources below use the all-five common output set: average input/repetition values within each family, then weight families equally. Missing outputs receive no zero-error substitution. Partial results, if any, retain their status. All-attempt rows and raw resources remain in the evidence.", "",
              "| Method | Success / scheduled | Partial / timeout / failed / missing / unrun / other | Common normalized RF | Common mean wall s | Common mean peak RSS MiB |", "|---|---:|---|---:|---:|---:|"]
    for method in METHODS:
        item = method_rows[method]
        counts = statuses(r["status"] for r in five_rows if r["method"] == method)
        lines.append("| %s | %d / 112 | %s | %s | %s | %s |" % (method, counts["success"], " / ".join(str(counts[key]) for key in STATUS_KEYS[1:]),
                     number(item["unrooted_rf_normalized"], 6), number(item["wall_seconds"], 6), number(None if item["process_peak_rss_bytes"] is None else item["process_peak_rss_bytes"] / 2**20, 6)))
    non_success = [row for row in five_rows if row["status"] != "success"]
    if non_success:
        lines += ["", "Every non-success execution remains explicit:", "",
                  "| Input / method / repetition | Status | Observed wall s | Peak RSS MiB | Execution key |",
                  "|---|---|---:|---:|---|"]
        for row in non_success:
            rss = row.get("process_peak_rss_bytes")
            lines.append("| %s / %s / %s | %s | %s | %s | `%s` |" %
                         (plain(row["dataset"]), row["method"], row["repetition"], row["status"],
                          number(row.get("wall_seconds")), number(None if rss is None else rss / 2**20), row["key"]))
    else:
        lines += ["", "Non-success execution rows: **0/560** (partial/timeout/failed/missing/unrun/other all zero)."]
    cfg = five_protocol["config"]
    lines += ["", "One fresh repetition per method/input, seed %s, one worker, %s-second wall ceiling and native total counted-evaluation ceiling %s. Equal wall ceilings do not match consumed wall/CPU time or likelihood evaluations; GeneRax and aioi retain their own convergence criteria. These timings describe the final binary, not a causal comparison against historical five-method timings." %
              (cfg["seed"], cfg["budget_seconds"], cfg["aioi_total_cap"]), "",
              "## Outcome inventory and retained failures", "",
              "Counts are success / partial / timeout / failed / missing / unrun / other. Planned execution slots must be complete before this report is generated.", "",
              "| Scope | Outcomes |", "|---|---|"]
    for name, series in (("Old-base initial screening", initial), ("Old-base confirmation screening", confirmation),
                         ("Publication-base combined panel", integration["measurements"])):
        for kind, values in series["process_statuses"].items():
            lines.append("| %s %s | %s |" % (name, kind.replace("_", " "), status_text(values)))
    lines += ["| Completed inference, including warmup | " + status_text(inference_status) + " |",
              "| Standing five methods | " + status_text(five_status) + " |", "",
              "Intentionally unmeasured static proposals: " + ", ".join(evidence["limits"]["static_unmeasured_proposals"]) + ". These have assessment reports; they are not silently missing benchmark rows.", ""]
    if preparation_failures:
        for failure in preparation_failures:
            lines += ["An earlier input-preparation attempt failed before inference: `%s`. Error: `%s`. Its copied inputs, original driver and receipt remain under `%s`. The corrected scope checks data/dataset inputs and explicitly records saved manifest entries outside that copy scope. No scientific method run from that setup attempt is relabeled successful or pooled into the 560-row final panel." %
                      (failure["record"]["path"], plain(failure["error"]), str(Path(failure["record"]["path"]).parent)), ""]
    lines += ["## Reproduction and limits", "",
              "The study uses the same Apple M2 Max / Apple Clang 21 Release flags and pinned BEAGLE dependency. Builds, tests, audits and timing series use the existing shared execution lock and do not overlap within this study; unrelated user/OS work and a long-running inference remain possible noise. P02 reaches only the opt-in cached shared-root path at ≥1000 taxa. Small standing inputs do not measure that path; no large-family completed-ML claim is made.", "",
              "Reproducible entrypoints are `setup.py`, `build.py`, `measure.py`, `confirm.py`, `audit_measurements.py`, `integration.py`, `delivery.py`, `inference_pairs.py` and this readout under `benchmarks/performance_12_20261025/`, run with the documented `run_serial.py` wrapper where required. Actual commands, exits, source/binary/library identities, input inventories, raw paths, each retained initial regression and final limits are in [evidence.json](evidence.json). The original 37/31-condition screening, refreshed 23-condition combined panel, historical documentation blocks and downloaded specification bundle remain distinct and preserved.", ""]
    report = "\n".join(lines)
    chosen_names = ", ".join(selected) if selected else "none"
    latest = [BEGIN, "## Twelve-proposal runtime study, " + version + " (2026-10-25)", "",
              "Twelve separate subagent assessments; selected **" + chosen_names + "**. Publication integrates refreshed main `%s` (%s), retains its certified sequence candidate frontiers, and adds these four changes as %s. The old %s screening (37 initial / 31 confirmation conditions) is preserved separately from the actual new-baseline combined panel." %
              (publication["sha"], integration["baseline_version"], version, screening_version), "",
              "The refreshed baseline and final combined libraries pass **23 conditions / 161 exact measured kernel pairs**, with no median wall ratio above 1.03. Each selected proposal passes a ≥6/7 faster-pair benefit gate with ≥5% wall reduction or fewer C++ allocations. Confirmed benefits apply to these kernels; complete inference has no general speedup claim. Initial regressions and rejected proposals remain visible.", "",
              "Final native Release **%d/%d**, development-reference Release **%d/%d**, full Debug ASan+UBSan (-O1 -g, assertions enabled) **%d/%d** CTests pass; installed version/JSON/history/trace contracts pass. macOS leak detection is off." %
              (checks["native"]["passed"], checks["native"]["total"], checks["reference"]["passed"], checks["reference"]["total"], checks["safety"]["passed"], checks["safety"]["total"]), "",
              "Exact completed-inference controls compare refreshed main with the final combined executable: **%d/%d processes**, **%d/%d measured pairs**, with equal scientific outputs and work. Fresh standing five-method panel: **560 rows / 112 inputs / 20 families**, statuses `%s`, reused/imported rows **0**, common output/success pairs **%d/%d**. All GeneRax DL/DTL and aioi DL/DTL/DTLX rows and limits are retained. Shared 60s wall ceilings are distinct from consumed time or native evaluation counts." %
              (inference_status["success"], len(inference_rows), 7 * len(inference), 7 * len(inference), json.dumps(dict(Counter(r["status"] for r in five_rows)), sort_keys=True), five["common_pairs"], five["complete_pairs"]), "",
              "[Twelve decisions, kernel tables, initial regressions and limits](performance_12_20261025/report.md) · [Commands, hashes and evidence](performance_12_20261025/evidence.json)", END]
    block = "\n".join(latest)
    status_doc = block_after_heading(ROOT / "docs/implementation_status.md", block)
    comparison_doc = block_after_heading(ROOT / "docs/five_method_comparison.md", block)
    DOCS.mkdir(parents=True, exist_ok=True)
    (DOCS / "evidence.json").write_text(json.dumps(evidence, indent=2, allow_nan=False) + "\n")
    (DOCS / "report.md").write_text(report)
    (ROOT / "docs/implementation_status.md").write_text(status_doc)
    (ROOT / "docs/five_method_comparison.md").write_text(comparison_doc)
    print(json.dumps(dict(status="pass", version=version, selected=selected, report=str(DOCS / "report.md"),
                          evidence=str(DOCS / "evidence.json"), initial_cells=len(initial["cells"]), confirmation_cells=len(confirmation["cells"]),
                          integrated_cells=len(integration["measurements"]["cells"]), publication_base=publication["sha"])))


if __name__ == "__main__":
    main()
