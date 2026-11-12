"""Paired runtime comparison of serial and concurrent LOCUSKIT families."""

import argparse
from collections import defaultdict
import gzip
import json
import os
from pathlib import Path
import re
import signal
import statistics
import subprocess
import tempfile
import time

from audit_fish_inputs import sha


def process_tree_rss(root):
    data = subprocess.check_output(["/bin/ps", "-axo", "pid=,ppid=,rss="], text=True)
    children = defaultdict(list)
    rss = {}
    for line in data.splitlines():
        pid, parent, kib = map(int, line.split())
        children[parent].append(pid)
        rss[pid] = kib * 1024
    todo = [root]
    total = 0
    while todo:
        pid = todo.pop()
        total += rss.get(pid, 0)
        todo.extend(children[pid])
    return total


def run(command, env, output):
    peak = 0
    start = time.monotonic()
    status = "success"
    with output.open("w+") as log:
        with subprocess.Popen(["/usr/bin/time", "-lp", *map(str, command)], env=env, stdout=log,
                              stderr=log, start_new_session=True) as child:
            while child.poll() is None:
                peak = max(peak, process_tree_rss(child.pid))
                if time.monotonic() - start > 180:
                    os.killpg(child.pid, signal.SIGKILL)
                    status = "timeout"
                    break
                try:
                    child.wait(timeout=0.1)
                except subprocess.TimeoutExpired:
                    continue
            if status == "success" and child.returncode != 0:
                status = "failed"
        log.seek(0)
        detail = log.read()
    result = {"status": status, "rss": peak}
    if status != "success":
        return result | {"log": detail}
    timing = {key: float(re.search(rf"^{key}\s+(\d+\.\d+)$", detail, re.M)[1])
              for key in ("real", "user", "sys")}
    return result | {"wall": timing["real"], "cpu": timing["user"] + timing["sys"]}


def sample(cohort, panel, audit):
    if panel == "yeast":
        focals = sorted(cohort.glob("inputs/*/physical-focals.tsv"))
        expected = {row["family"]: row["context"]["context_sha256"] for row in map(
            json.loads, (cohort / "results.jsonl").read_text().splitlines())}
        loci, proteins = cohort / "yeast/loci.tsv", cohort / "yeast/proteins.faa"
        size = 158
    else:
        with gzip.open(audit, "rt") as stream:
            expected = {name: row["sha256"] for name, row in json.load(stream)["results"].items()}
        focals = sorted(cohort.glob("families/*/mapping.tsv"))
        loci, proteins = cohort / "loci.tsv", cohort / "proteins.faa"
        size = 120
    if len(focals) != size or {path.parent.name for path in focals} != expected.keys():
        raise ValueError(f"Wrong {panel} inventory")
    return focals, loci, proteins, expected


def measure(focals, loci, proteins, expected, locuskit, env, jobs, root):
    root.mkdir()
    manifest = root / "jobs.tsv"
    manifest.write_text("focal_tsv\tout_file\n" + "".join(
        f"{path}\t{path.parent.name}.tsv\n" for path in focals))
    command = [locuskit, "neighbors-batch", "--manifest_tsv", manifest, "--loci_tsv", loci,
               "--protein_fasta", proteins, "--window", "4", "--threads", "1",
               "--evalue_cutoff", "0.01"]
    if jobs is not None:
        command.extend(["--jobs", str(jobs)])
    result = run(command, env, root / "timing.log")
    hashes = {name: sha(root / f"{name}.tsv") for name in expected
              if (root / f"{name}.tsv").is_file()}
    result.update(hashes=hashes, missing=sorted(expected.keys() - hashes.keys()),
                  mismatched=sorted(name for name in hashes if hashes[name] != expected[name]))
    return result


def run_panel(path, panel, args, root, env):
    inputs = sample(path, panel, args.fish_audit)
    root.mkdir()
    default = measure(*inputs, args.locuskit, env, None, root / "default")
    rounds = []
    parallel = args.parallel_jobs
    for index in range(6):
        order = (1, parallel) if index % 2 == 0 else (parallel, 1)
        rows = {jobs: measure(*inputs, args.locuskit, env, jobs, root / f"{index}-{jobs}")
                for jobs in order}
        rounds.append(rows)
        print(panel, index, {jobs: {metric: rows[jobs].get(metric)
                                     for metric in ("status", "wall", "cpu", "rss")}
                            for jobs in order}, flush=True)
    valid = all(row["status"] == "success" and not row["mismatched"] and not row["missing"]
                for row in [default, *(row for group in rounds for row in group.values())])
    ratios = {metric: statistics.median(rows[parallel][metric] / rows[1][metric]
                                        for rows in rounds[1:])
              for metric in ("wall", "cpu", "rss")} if valid else {}
    return {"ratios": ratios, "default": default, "rounds": rounds, "valid": valid}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("locuskit", "diamond", "yeast", "fish", "fish-audit", "output"):
        parser.add_argument("--" + arg, type=Path, required=True)
    parser.add_argument("--parallel-jobs", type=int, default=4)
    args = parser.parse_args()
    if args.parallel_jobs < 2:
        parser.error("--parallel-jobs must be at least two")
    if sha(args.diamond) != "36b7b88ddcc8c1318a77283b4e95e2dad4ff9fe1d6966b3c9f8b29512eb1aff4":
        raise ValueError("Wrong DIAMOND build")
    env = os.environ | {"PATH": f"{args.diamond.resolve().parent}{os.pathsep}{os.environ['PATH']}"}
    with tempfile.TemporaryDirectory(prefix="locuskit-neighbor-jobs-") as temp:
        root = Path(temp)
        results = {panel: run_panel(getattr(args, panel), panel, args, root / panel, env)
                   for panel in ("yeast", "fish")}
    args.output.write_bytes(gzip.compress((json.dumps(results, sort_keys=True) + "\n").encode(),
                                          mtime=0))
    print({panel: data["ratios"] for panel, data in results.items()})


if __name__ == "__main__":
    main()
