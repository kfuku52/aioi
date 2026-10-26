#!/usr/bin/env python3
"""Render the completed delivery receipts without importing historical timings."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[2]


def load(p):
    return json.loads(p.read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    base = args.directory.resolve()
    receipt = load(base / "receipt.json")
    assert receipt["status"] == "pass"
    audit = load(base / "five-audit.json")
    assert audit["all_inferences_success"]
    evidence = ROOT / "docs/validation/traversal-locality-20261026"
    evidence.mkdir(parents=True, exist_ok=False)
    names = ["receipt.json", "control.json", "release/receipt.json", "scalar/receipt.json",
             "release/native-tests.log", "release/reference-tests.log", "scalar/native-tests.log",
             "safety-tests.log", "profile-audit/summary.json", "profile-audit/protocol.json",
             "kernel-pairs/summary.json", "kernel-pairs/protocol.json", "kernel-pairs/calibration.json",
             "standing-cli/summary.json", "standing-cli/protocol.json", "supplemental-cli/summary.json",
             "supplemental-cli/protocol.json", "five-suite.json", "five/protocol.json",
             "five/summary.json", "five/comparison.md", "five-audit.json"]
    manifest = {}
    for name in names:
        source = base / name
        target = evidence / name.replace("/", "-")
        shutil.copyfile(source, target)
        manifest[target.name] = dict(source=str(source), sha256=hashlib.sha256(target.read_bytes()).hexdigest())
    (evidence / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    kernels = load(base / "kernel-pairs/summary.json")
    standing = load(base / "standing-cli/summary.json")
    supplemental = load(base / "supplemental-cli/summary.json")
    five = load(base / "five/summary.json")
    best = min(kernels, key=lambda x: x["median_ratio"])
    worst_jc = max(x["median_ratio"] for x in kernels if x["model"] == "JC")
    counts = [int(re.search(r"0 tests failed out of (\d+)", (base / name).read_text())[1]) for name in
              ("release/native-tests.log", "release/reference-tests.log", "scalar/native-tests.log", "safety-tests.log")]
    summary = (f"Four loop interchanges align sequence message/profile traversal with existing site/category/state storage. "
               f"Against published base `{receipt['base']}`, the best fixed branch-profile workload "
               f"({best['model']}, {best['tips']} leaves/{best['sites']} sites, {best['shape']}) has "
               f"wall/CPU ratios {best['median_ratio']:.5f}/{best['median_cpu_ratio']:.5f}, "
               f"{(1-best['median_ratio'])*100:.2f}% shorter wall time. JC local kernels can regress by "
               f"{max(0,(worst_jc-1)*100):.2f}%. Complete standing inference timings remain descriptive; "
               "general or maximum-scale inference speedup is not established.")
    checks = (f"Release native {counts[0]}/{counts[0]}, reference-enabled {counts[1]}/{counts[1]} "
              f"(including {counts[1]-counts[0]} development references), SIMD-OFF {counts[2]}/{counts[2]}, "
              f"Debug-O1 ASan/UBSan {counts[3]}/{counts[3]} pass. macOS LeakSanitizer is unavailable; "
              "Linux/x86 safety and timing are separate. Install/version contracts pass. "
              "All 21 original bundle files and the manifest match the publication predecessor byte-for-byte.")
    ef = "validation/traversal-locality-20261026/"
    lines = [f"# Traversal locality performance ({receipt['version']})", "", summary, "", checks, "",
             "State sums and normalization retain their original arithmetic order. The x86 fixed-row category "
             "dispatch, public APIs, formats, search settings and model scope are unchanged. The isolated "
             "control replaces only the sequence translation unit, retaining candidate version metadata, "
             "compiler flags, core archive and BEAGLE libraries; its link map excludes the candidate object.", "",
             f"The exact IEEE audit completes {load(base/'profile-audit/summary.json')['attempts']}/48 processes; "
             "all cached/full profiles, coefficients, scales, likelihoods and derivatives agree, including "
             "changed parameters, workspace release and zero/short edges. Every one of 84 measured kernel "
             "pairs and 35 measured CLI pairs has matching scientific output and work.", "",
             "Apple M2 Max/macOS, AppleClang Release, one CPU worker, shared host. Build/test/timing "
             "series use the common execution gateway. Each kernel excludes a process warmup; all comparisons "
             "exclude one outer warmup pair and retain seven alternating pairs. Ratios are candidate/control "
             "paired medians; peak RSS does not measure retained owned bytes. CPU time rounded to zero "
             "does not establish a speedup.", "",
             "| Model | Leaves/sites | Shape | Wall ratio | CPU ratio | Peak RSS ratio |",
             "|---|---:|---|---:|---:|---:|"]
    for row in kernels:
        lines.append(f"| {row['model']} | {row['tips']}/{row['sites']} | {row['shape']} | {row['median_ratio']:.5f} | {row['median_cpu_ratio']:.5f} | {row['median_rss_ratio']:.5f} |")
    lines += ["", "| Whole CLI | Exact measured pairs | Wall ratio | Status including warmup |", "|---|---:|---:|---|"]
    for row in standing:
        lines.append(f"| {row['method']} | {row['pairs']}/7 | {row['median_ratio']:.5f} | {row['statuses']} |")
    for row in supplemental["summaries"]:
        lines.append(f"| bounded {row['model']} | {row['equivalent_measured_pairs']}/7 | {row['median_ratios']['wall']:.5f} | {row['statuses']} |")
    lines += ["", "The bounded DNA/AA fixtures have 32 species/64 genes/512 sites, fixed parameters, "
              "one round and 300 evaluations. All 32 commands retain exit6/budget_exhausted status. "
              "These are matched partial prefixes, not converged ML inference or a new accuracy cohort. "
              "Whole-command wall regressions must stay within 3% and supplemental median peak RSS within 10%; "
              "all registered gates pass. No RAM saving is claimed.", ""]
    table = ["| Method | Success/planned | Common RF | Family-mean wall s | Family-mean peak MiB |",
             "|---|---:|---:|---:|---:|"]
    for row in five["methods"]:
        table.append(f"| {row['method']} | {row['statuses'].get('success',0)}/{row['runs']} | {row['unrooted_rf_normalized']:.5f} | {row['wall_seconds']:.5f} | {row['process_peak_rss_bytes']/2**20:.4f} |")
    panel = (f"The actual {receipt['version']} executable refreshes all five methods: 560/560 success, "
             f"112/112 common inputs, 20 existing families, reuse/import0. Status denominators: `{audit['statuses']}`. "
             "All methods were fixed before outcomes. The panel has one repeat and 60s whole-command ceilings, "
             "500000 native evaluations, 100 rounds/K24/SPR5/seed0. Family means receive equal weight. "
             "Equal wall ceilings do not match consumed CPU or evaluation counts and tool-specific stopping "
             "rules remain distinct. No cross-tool speed superiority or new accuracy cohort is claimed.")
    lines += [panel, "", *table, "", f"Independent audit checks: `{audit['checks']}`; maximum independent JC error "
              f"{audit['maximum_independent_JC_error']:.3g}.", "",
              f"[Delivery receipt]({ef}receipt.json) · [Exact source difference]({ef}control.json) · "
              f"[Five-method audit]({ef}five-audit.json) · [Evidence inventory]({ef}manifest.json) · "
              "[Reproduction protocol](../benchmarks/traversal_locality_20261026/README.md)", ""]
    (ROOT / "docs/traversal_locality_20261026.md").write_text("\n".join(lines))
    for name, body in [("implementation_status.md", summary + "\n\n" + checks + "\n\n" + panel),
                       ("five_method_comparison.md", panel + "\n\n" + "\n".join(table))]:
        path = ROOT / "docs" / name
        text = path.read_text(); first, rest = text.split("\n", 1)
        section = (f"\n\n<!-- BEGIN TRAVERSAL LOCALITY 20261026 -->\n## Traversal locality {receipt['version']} (2026-10-26 JST)\n\n"
                   + body + "\n\n[Detailed conditions, tradeoffs and evidence](traversal_locality_20261026.md).\n"
                   "<!-- END TRAVERSAL LOCALITY 20261026 -->\n")
        if name == "five_method_comparison.md":
            path.write_text(section.lstrip() + "\n" + text)
        else:
            path.write_text(first + section + rest)


if __name__ == "__main__":
    main()
