#!/usr/bin/env python3
"""Alternating whole-inference timing with exact scientific-output comparison."""
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks/generax"))
import fair_compare as fair
if platform.system() == "Linux":
    import fair_compare_linux
    fair_compare_linux.install(fair.__dict__)


def scientific(record):
    return {k: v for k, v in record.items() if k not in
            {"runtime", "arguments", "outputs", "git_commit", "local_msc_profile_seconds"}}


def metric_ratio(after, before):
    # GNU time reports CPU to hundredths of a second. A measured zero is
    # insufficient precision for a ratio on either side, not evidence of zero CPU work.
    return after / before if before > 0 and after > 0 else None


def command(binary, family, model, mode, folder, profile=False):
    data = Path(os.environ.get("AIOI_EDGE_INPUTS", str(ROOT / "benchmarks/results/generax-fig5-pilot-20261018-v3/inputs"))) / family
    args = [str(binary), mode, "--species-tree", str(data / "species.nwk"),
            "--gene-tree", str(data / "initial.nwk"), "--alignment", str(data / "alignment.fasta"),
            "--mapping", str(data / "mapping.tsv"), "--datatype", "aa", "--model", model,
            "--parameter-mode", "ml", "--reconciliation", "DTL" if mode == "infer" else "none",
            "--root-search", "all" if mode == "infer" else "fixed", "--root-support", "off",
            "--threads", "1", "--seed", "0", "--prefix", str(folder / "aioi")]
    if mode == "infer":
        args += ["--topology-moves", "spr", "--spr-radius", "5", "--candidate-refinements", "24",
                 "--max-evaluations", "999999999971", "--max-rounds", "100000000",
                 "--sequence-seed", "off"]
    if profile:
        args += ["--profile-timing", str(folder / "timing.json")]
    return args


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--before", type=Path, required=True)
    parser.add_argument("--after", type=Path, required=True)
    parser.add_argument("--profile-only", action="store_true")
    parser.add_argument("--repetitions", type=int, default=5)
    parser.add_argument("--condition-index", type=int, choices=range(8))
    options = parser.parse_args()
    if options.repetitions < 1:
        parser.error("At least one registered timing repetition is required")
    out = options.base.resolve()
    out.mkdir(exist_ok=False)
    binaries = {"baseline": options.before.resolve(), "candidate": options.after.resolve()}
    conditions = [(f, m, mode) for f in ["HBG284212_sim", "HBG284388_sim"]
                  for m in ["LG+G4+I", "WAG"] for mode in ["evaluate", "infer"]]
    if options.condition_index is not None:
        conditions = [conditions[options.condition_index]]
    inputs = {}
    for family, model, mode in conditions:
        data = Path(os.environ.get("AIOI_EDGE_INPUTS", str(ROOT / "benchmarks/results/generax-fig5-pilot-20261018-v3/inputs"))) / family
        for name in ["species.nwk", "initial.nwk", "alignment.fasta", "mapping.tsv"]:
            path = data / name
            inputs[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    fair.dump(out / "protocol.json", dict(conditions=conditions, repetitions=options.repetitions, warmups=1,
              external_watchdog_seconds=600, host=fair.host(),
              input_sha256=inputs,
              engines={k: fair.engine(v) for k, v in binaries.items()},
              exact_record_exclusions=["runtime", "arguments", "outputs", "git_commit", "local_msc_profile_seconds"],
              completion="Require every timed inference to finish successfully; retain every unsuccessful/unrun row"))
    rows, differences, summary = [], [], []
    for family, model, mode in conditions:
        feasible = True
        for rep in ([-1] if options.profile_only else range(-1, options.repetitions)):
            if rep >= 0 and not feasible:
                rows.extend(dict(family=family, model=model, mode=mode, repetition=rep,
                                 variant=v, status="not-run-incomplete-preflight") for v in binaries)
                continue
            pair = {}
            order = ["baseline"] if options.profile_only else (
                ["baseline", "candidate"] if rep == -1 or rep % 2 == 0 else ["candidate", "baseline"])
            for variant in order:
                folder = out / f"{family}-{model}-{mode}-{rep}-{variant}"
                args = command(binaries[variant], family, model, mode, folder, options.profile_only)
                row = dict(family=family, model=model, mode=mode, repetition=rep, variant=variant,
                           **fair.execute(args, folder, time.perf_counter() + 600))
                rows.append(row)
                pair[variant] = row
                fair.dump(out / "samples.json", rows)
                print(f"{family} {model} {mode} {rep} {variant}: {row['status']} {row['wall_seconds']:.3f}s", flush=True)
            if options.profile_only:
                continue
            if any(r["status"] != "success" for r in pair.values()):
                feasible = False
                differences.append(dict(family=family, model=model, mode=mode, repetition=rep, kind="incomplete"))
                continue
            paths = [Path(pair[v]["folder"]) for v in ["baseline", "candidate"]]
            records = [scientific(fair.read(p / "aioi.run.json")) for p in paths]
            if records[0] != records[1]:
                differences.append(dict(family=family, model=model, mode=mode, repetition=rep,
                                        kind="scientific-record", fields=[k for k in records[0] if records[0][k] != records[1].get(k)]))
            for suffix in ["gene_tree.nwk", "search.jsonl"]:
                files = [p / ("aioi." + suffix) for p in paths]
                if files[0].exists() != files[1].exists() or files[0].exists() and files[0].read_bytes() != files[1].read_bytes():
                    differences.append(dict(family=family, model=model, mode=mode, repetition=rep, kind=suffix))
        measured = [r for r in rows if (r["family"], r["model"], r["mode"]) == (family, model, mode) and r["repetition"] >= 0]
        ratios = []
        for rep in range(options.repetitions):
            pair = {r["variant"]: r for r in measured if r["repetition"] == rep}
            if len(pair) == 2 and all(r["status"] == "success" for r in pair.values()):
                ratios.append({k: metric_ratio(pair["candidate"][k], pair["baseline"][k])
                               for k in ["wall_seconds", "cpu_seconds", "process_peak_rss_bytes"]})
        entry = dict(family=family, model=model, mode=mode, pairs=ratios,
                     statuses=dict(collections.Counter(r["status"] for r in measured)),
                     medians={k: statistics.median([r[k] for r in ratios if r[k] is not None])
                              if any(r[k] is not None for r in ratios) else None
                              for k in ["wall_seconds", "cpu_seconds", "process_peak_rss_bytes"]})
        summary.append(entry)
        fair.dump(out / "summary.json", dict(summary=summary, differences=differences,
                  statuses=dict(collections.Counter(r["status"] for r in rows)), rows=len(rows)))
    fair.dump(out / "inventory.json", {str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in out.rglob("*") if p.is_file() and p.name != "inventory.json"})
    if differences:
        raise SystemExit("Scientific-output/completion gate failed; all rows retained")


if __name__ == "__main__":
    main()
