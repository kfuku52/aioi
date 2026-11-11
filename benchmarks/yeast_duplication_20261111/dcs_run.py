"""Run the DCS probe against sealed ordinary-search outputs."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "natural_hgt_20261111"))
from run_pilot import execute, sha


def load_jsonl(text):
    return [json.loads(line) for line in text.splitlines()]


def probe(binary, output, group, case, fit, inputs, result, diagnostic=False):
    name = case["family"]
    kind = "diagnose" if diagnostic else "rerank"
    row = {"group": group, "family": name, "kind": kind}
    if fit["status"] != "success":
        return row | {"status": "baseline_" + fit["status"]}
    tree = result / "aioi.gene_tree.nwk"
    report = result / "aioi.run.json"
    if sha(tree) != fit["tree_sha256"] or sha(report) != fit["run_sha256"]:
        raise RuntimeError(f"Fit evidence changed for {name}")
    if any(sha(inputs / path) != expected for path, expected in case["inputs"].items()):
        raise RuntimeError(f"Inputs changed for {name}")
    work = output / (name + "-" + kind)
    work.mkdir()
    command = [str(binary), str(inputs / "species.nwk"), str(inputs / "mapping.tsv"), str(tree), str(report)]
    if diagnostic:
        path = work / "copies.json"
        path.write_text(json.dumps(case["tracks"], sort_keys=True))
        command.append(str(path))
    row.update(execute(command, work))
    if row["limit_reason"]:
        return row | {"status": row["limit_reason"][0]}
    if row["exit_code"]:
        return row | {"status": "failed", "error": (work / "stderr.log").read_text().strip()}
    return row | {"status": "success", "result": json.loads((work / "stdout.log").read_text())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("yeast_cache", type=Path)
    parser.add_argument("yeast_archives", type=Path)
    parser.add_argument("probe", type=Path)
    parser.add_argument("--diagnostics-only", action="store_true")
    args = parser.parse_args()
    base, cache, binary = args.base.resolve(), args.yeast_cache.resolve(), args.probe.resolve()
    output = base / ("diagnostics-followup" if args.diagnostics_only else "probes")
    output.mkdir()
    fits = {r["family"]: r for r in load_jsonl((base / "fit.jsonl").read_text())}
    synthetic = json.loads((base / "manifest.json").read_text())
    jobs = [(str(case["eta"]), case, fits[case["family"]], base / "inputs" / case["family"],
             base / "fit" / case["family"], False) for case in synthetic["cases"]]
    with ZipFile(args.yeast_archives / "pilot-inputs.zip") as zipped:
        yeast = json.loads(zipped.read("manifest.json"))
    with ZipFile(args.yeast_archives / "pilot-run-evidence.zip") as zipped:
        fit_rows = load_jsonl(zipped.read("results.jsonl"))
        yeast_execution = json.loads(zipped.read("execution.json"))
    if yeast_execution["binaries"]["aioi"]["sha256"] != synthetic["binary_sha256"]:
        raise RuntimeError("Yeast and confirmation used different aioi binaries")
    yeast_fits = {r["family"]: r for r in fit_rows if r["method"] == "aioi_DTLX"}
    for case in yeast["families"]:
        name = case["family"]
        fit = yeast_fits[name]
        baseline = fit | {"tree_sha256": fit["gene_tree_sha256"], "run_sha256": fit["history_sha256"]}
        for diagnostic in ([False, True] if case["mode"] == "masked" else [False]):
            jobs.append((case["mode"], case, baseline, cache / "inputs" / name,
                         cache / "results" / name / "aioi_DTLX", diagnostic))
    if args.diagnostics_only:
        jobs = [job for job in jobs if job[-1]]
    def run(job):
        return probe(binary, output, *job)
    log = base / ("diagnostics-followup.jsonl" if args.diagnostics_only else "probe.jsonl")
    with ThreadPoolExecutor(max_workers=4) as pool, log.open("w") as stream:
        for row in pool.map(run, jobs):
            print(json.dumps(row), file=stream, flush=True)


if __name__ == "__main__":
    main()
