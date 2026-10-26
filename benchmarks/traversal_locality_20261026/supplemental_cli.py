#!/usr/bin/env python3
"""Paired bounded sequence-only CLI regressions on predeclared synthetic inputs."""
import argparse
import collections
import json
import os
from pathlib import Path
import random
import re
import statistics
import sys
import time

assert os.environ.get("AIOI_ROUND2_LOCK_HELD") == "1", "Use run_serial.py"
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks/generax"))
import fair_compare as f

NORMALIZER = ROOT / "benchmarks/tree_search_kernels_20261025/cli_pairs.py"
SEED = 2026102619
SPECIES, GENES, SITES = 32, 64, 512
REPETITIONS, CEILING = 7, 60
CASES = [("dna", "GTR+G4+I", "ACGT"), ("aa", "LG+G4+I", "ACDEFGHIKLMNPQRSTVWY")]


# These are the normalization rules used by tree_search_kernels_20261025/cli_pairs.py.
# Only version/provenance, timing, and RSS fields are excluded; model/backend,
# parameters, patterns, search work, scores, warnings, and status remain compared.
def normalize(value):
    if isinstance(value, dict):
        return {k: normalize(v) for k, v in value.items() if k != "software_version"}
    if isinstance(value, list):
        return [normalize(v) for v in value]
    return value


def scientific(path):
    value = f.read(path)
    for key in ["arguments", "local_msc_profile_seconds", "git_commit"]:
        value.pop(key, None)
    for key in ["seconds", "peak_rss_bytes"]:
        value.get("runtime", {}).pop(key, None)
    return normalize(value)


def canonical(value):
    # Serialization also distinguishes signed zero, unlike Python float equality.
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def shape(first, last, prefix, root=True):
    if last - first == 1:
        return f"{prefix}{first}:0.07"
    middle = (first + last) // 2
    node = "(" + shape(first, middle, prefix, False) + "," + shape(middle, last, prefix, False) + ")"
    return node if root else node + ":0.1"


def fixtures(directory):
    directory.mkdir()
    (directory / "species.nwk").write_text(shape(0, SPECIES, "s") + ";\n")
    (directory / "gene.nwk").write_text(shape(0, GENES, "g") + ";\n")
    (directory / "mapping.tsv").write_text("gene\tspecies\n" + "".join(f"g{i}\ts{i % SPECIES}\n" for i in range(GENES)))
    rng = random.Random(SEED)
    for datatype, _, alphabet in CASES:
        (directory / f"{datatype}.fasta").write_text("".join(
            f">g{i}\n" + "".join(rng.choice(alphabet) for _ in range(SITES)) + "\n" for i in range(GENES)))
    return {p.name: f.sha(p) for p in sorted(directory.iterdir())}


def command(binary, inputs, datatype, model, folder):
    args = [str(binary), "infer", "--species-tree", str(inputs / "species.nwk"),
            "--gene-tree", str(inputs / "gene.nwk"), "--alignment", str(inputs / f"{datatype}.fasta"),
            "--mapping", str(inputs / "mapping.tsv"), "--datatype", datatype, "--model", model,
            "--reconciliation", "none", "--parameter-mode", "fixed", "--root-search", "fixed",
            "--root-support", "off", "--topology-moves", "nni", "--max-rounds", "1",
            "--max-evaluations", "300", "--threads", "1", "--seed", "0",
            "--gamma-shape", "0.45", "--invariant-fraction", "0.3", "--prefix", str(folder / "aioi")]
    if datatype == "dna":
        args += ["--frequencies", "0.17,0.23,0.29,0.31", "--exchangeabilities", "0.4,1.2,0.6,1.7,0.8,1"]
    return args


def compare(pair):
    statuses = {k: dict(status=v["status"], exit_code=v.get("exit_code"),
                        finished_before_deadline=v.get("finished_before_deadline")) for k, v in pair.items()}
    valid = all(r["status"] in ["success", "partial"] and r["finished_before_deadline"] for r in pair.values())
    result = dict(statuses=statuses, status_equal=pair["baseline"]["status"] == pair["candidate"]["status"],
                  exit_code_equal=pair["baseline"].get("exit_code") == pair["candidate"].get("exit_code"))
    if not valid or not result["status_equal"] or not result["exit_code_equal"]:
        result["equivalent"] = False
        return result
    try:
        a, b = [Path(pair[v]["folder"]) for v in ["baseline", "candidate"]]
        records = [scientific(d / "aioi.run.json") for d in [a, b]]
        for variant, record in zip(["baseline", "candidate"], records):
            search = record.get("search")
            if not isinstance(search, dict) or type(search.get("evaluations")) is not int:
                raise ValueError("Missing native search/evaluation-work record")
            expected_status = "success" if pair[variant]["status"] == "success" else "budget_exhausted"
            if record.get("status") != expected_status:
                raise ValueError("Native run status disagrees with the observed process status")
            if record.get("exit_code") != pair[variant].get("exit_code"):
                raise ValueError("Native run exit code disagrees with the observed process exit")
        traces = [[normalize(json.loads(line)) for line in (d / "aioi.search.jsonl").read_text().splitlines()]
                  for d in [a, b]]
        result.update(record=canonical(records[0]) == canonical(records[1]),
                      tree=(a / "aioi.gene_tree.nwk").read_bytes() == (b / "aioi.gene_tree.nwk").read_bytes(),
                      trace=canonical(traces[0]) == canonical(traces[1]),
                      evaluation_work=canonical(records[0].get("search")) == canonical(records[1].get("search")),
                      work={v: records[i].get("search") for i, v in enumerate(["baseline", "candidate"])},
                      run_status={v: records[i].get("status") for i, v in enumerate(["baseline", "candidate"])})
        result["equivalent"] = all(result[k] for k in ["record", "tree", "trace", "evaluation_work"])
    except (OSError, ValueError, KeyError) as error:
        result.update(equivalent=False, artifact_error=str(error))
    return result


def resource_breakdown(folder):
    path = folder / "stderr.log"
    if not path.is_file():
        return None
    match = re.search(r"([.\d]+)\s+real\s+([.\d]+)\s+user\s+([.\d]+)\s+sys", path.read_text())
    return dict(time_real_seconds=float(match[1]), user_seconds=float(match[2]), system_seconds=float(match[3])) if match else None


def median(values):
    return statistics.median(values) if values else None


def main(arguments=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--aioi", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    options = parser.parse_args(arguments)
    directory = options.directory.resolve()
    directory.mkdir(parents=True, exist_ok=False)
    inputs = directory / "inputs"
    input_hashes = fixtures(inputs)
    engines = {"baseline": f.engine(options.baseline), "candidate": f.engine(options.aioi)}
    if not all(e.get("available") for e in engines.values()):
        raise RuntimeError("Both fingerprinted native engines must be available")
    planned = []
    for datatype, model, _ in CASES:
        for repetition in range(-1, REPETITIONS):
            for variant in (["baseline", "candidate"] if repetition < 0 or repetition % 2 == 0 else ["candidate", "baseline"]):
                folder = directory / "runs" / f"{datatype}-{repetition}-{variant}"
                planned.append(dict(datatype=datatype, model=model, variant=variant, repetition=repetition,
                                    warmup=repetition < 0, folder=str(folder), status="planned",
                                    command=command(engines[variant]["path"], inputs, datatype, model, folder)))
    protocol = dict(schema="aioi-traversal-locality-supplemental-cli-1", date="2026-10-26 JST",
                    scope="Input-only synthetic bounded sequence-only regression prefix; no accuracy cohort or full ML convergence claim",
                    fixture=dict(species=SPECIES, genes=GENES, sites=SITES, shape="balanced species and gene trees",
                                 generator="Python random.Random; iid unambiguous symbols, one stream DNA then AA",
                                 seed=SEED, inference_seed=0, python=sys.version, input_sha256=input_hashes,
                                 shared_files=["species.nwk", "gene.nwk", "mapping.tsv"],
                                 truth_available=False, selected_using_accuracy_or_timing=False),
                    methods=[dict(datatype=d, model=m, alphabet=a) for d, m, a in CASES],
                    warmup_pairs=1, measured_pairs=REPETITIONS, command_ceiling_seconds=CEILING,
                    parameter_mode="fixed", evaluation_cap=300, round_cap=1, threads=1,
                    substitution=dict(gamma_shape=0.45, invariant_fraction=0.3,
                                      dna_frequencies=[.17, .23, .29, .31], dna_exchangeabilities=[.4, 1.2, .6, 1.7, .8, 1]),
                    success_exit=0, partial_exit=6,
                    partial_policy="Retain and compare matching exit6/status/work prefixes; never call partial output ML-converged",
                    timing_policy="60-second whole-command ceiling does not imply matched consumed time; pair exact work/status before ratios",
                    comparison="Exact normalized scientific JSON, output tree bytes, ordered search JSONL and full search work; keep raw outputs",
                    normalization=dict(source=str(NORMALIZER), normalize_sha256=f.function_hash(NORMALIZER, "normalize"),
                                       scientific_sha256=f.function_hash(NORMALIZER, "scientific"),
                                       excluded=["recursive software_version", "arguments", "local_msc_profile_seconds", "git_commit", "runtime.seconds", "runtime.peak_rss_bytes"]),
                    guards=dict(whole_command_regression_threshold=1.03, interpretation="Descriptive guard; judge reproducibility with the parent study"),
                    standing_five_methods="Parent study executes the separately registered unchanged standing suite",
                    engines=engines, host=f.host(), planned_attempts=planned,
                    driver_sha256=f.sha(__file__), collector_sha256=f.sha(ROOT / "benchmarks/generax/fair_compare.py"))
    # All fixture bytes, hashes, commands, planned slots, limits and fingerprints
    # are durable before the first native timing starts.
    f.dump(directory / "protocol.json", protocol)
    rows = [dict(row) for row in planned]
    f.dump(directory / "attempts.json", rows)
    comparisons = []
    for datatype, model, _ in CASES:
        for repetition in range(-1, REPETITIONS):
            pair = {}
            for index, row in enumerate(rows):
                if row["datatype"] != datatype or row["repetition"] != repetition:
                    continue
                folder = Path(row["folder"])
                try:
                    measured = f.execute(row["command"], folder, time.perf_counter() + CEILING)
                    if measured["status"] in ["success", "partial"] and not measured["finished_before_deadline"]:
                        measured["status_before_deadline_check"] = measured["status"]
                        measured["status"] = "late-output"
                    row.update(measured, resource_breakdown=resource_breakdown(folder), output_inventory=f.inventory(folder))
                except Exception as error:
                    row.update(status="collector-error", exception=repr(error), finished_before_deadline=False)
                rows[index] = row
                pair[row["variant"]] = row
                f.dump(directory / "attempts.json", rows)
            comparison = dict(datatype=datatype, model=model, repetition=repetition, warmup=repetition < 0, **compare(pair))
            comparisons.append(comparison)
            f.dump(directory / "comparisons.json", comparisons)
    summaries = []
    for datatype, model, _ in CASES:
        valid_reps = {r["repetition"] for r in comparisons if r["datatype"] == datatype and not r["warmup"] and r["equivalent"]}
        eligible = [r for r in rows if r["datatype"] == datatype and r["repetition"] in valid_reps]
        ratios = {"wall": [], "cpu": [], "rss": []}
        for repetition in sorted(valid_reps):
            pair = {r["variant"]: r for r in eligible if r["repetition"] == repetition}
            for metric, field in [("wall", "wall_seconds"), ("cpu", "cpu_seconds"), ("rss", "process_peak_rss_bytes")]:
                a, b = [pair[v].get(field) for v in ["baseline", "candidate"]]
                if a is not None and b is not None and a > 0:
                    ratios[metric].append(dict(repetition=repetition, candidate_over_baseline=b / a))
        medians = {metric: median([r["candidate_over_baseline"] for r in values]) for metric, values in ratios.items()}
        summaries.append(dict(datatype=datatype, model=model, planned_measured_pairs=REPETITIONS,
                              equivalent_measured_pairs=len(valid_reps), paired_ratios=ratios, median_ratios=medians,
                              median_resources={v: {field: median([r[field] for r in eligible if r["variant"] == v and r.get(field) is not None])
                                                    for field in ["wall_seconds", "cpu_seconds", "process_peak_rss_bytes"]}
                                                for v in ["baseline", "candidate"]},
                              statuses={v: dict(collections.Counter(r["status"] for r in rows if r["datatype"] == datatype and r["variant"] == v))
                                        for v in ["baseline", "candidate"]},
                              differences=[r for r in comparisons if r["datatype"] == datatype and not r["equivalent"]],
                              regression_gt_3pct=medians["wall"] > 1.03 if medians["wall"] is not None else None,
                              partials_are_not_ml_convergence=True))
    final_engines = {v: f.engine(Path(e["path"])) for v, e in engines.items()}
    final_inputs = {p.name: f.sha(p) for p in sorted(inputs.iterdir())}
    final = dict(schema="aioi-traversal-locality-supplemental-cli-summary-1", scope=protocol["scope"],
                 planned_attempts=len(planned), attempts=len(rows), comparisons=comparisons, summaries=summaries,
                 engines_unchanged=engines == final_engines, inputs_unchanged=input_hashes == final_inputs,
                 all_planned_slots_executed=all(r["status"] != "planned" for r in rows),
                 all_scientific_pairs_equivalent=all(r["equivalent"] for r in comparisons))
    f.dump(directory / "summary.json", final)
    print(json.dumps(final, allow_nan=False), flush=True)
    if not all(final[k] for k in ["engines_unchanged", "inputs_unchanged", "all_planned_slots_executed", "all_scientific_pairs_equivalent"]):
        raise SystemExit("Inspect retained supplemental CLI failures/differences")


if __name__ == "__main__":
    main()
