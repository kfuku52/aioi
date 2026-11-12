"""Compare separate LOCUSKIT commands against one shared annotation read."""

import argparse
import hashlib
import json
import os
import re
import resource
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def run(command, source, diamond_dir):
    env = os.environ | {"PYTHONPATH": str(source), "PATH": f"{diamond_dir}{os.pathsep}{os.environ['PATH']}"}
    result = subprocess.run(["/usr/bin/time", "-l", sys.executable, "-m", "locuskit", *command],
                            env=env, capture_output=True, text=True, timeout=180, check=True)
    return int(re.search(r"(\d+)\s+maximum resident set size", result.stderr)[1])


def measure(arm, families, root, cohort, diamond, sources, archived):
    root.mkdir()
    outputs = [(focal, root / f"{focal.parent.name}.tsv") for focal in families]
    manifest = root / "jobs.tsv"
    manifest.write_text("focal_tsv\tout_file\n" + "".join(f"{focal}\t{out.name}\n" for focal, out in outputs))
    common = ["--loci_tsv", str(cohort / "yeast/loci.tsv"), "--protein_fasta",
              str(cohort / "yeast/proteins.faa"), "--threads", "1", "--window", "4",
              "--evalue_cutoff", "0.01"]
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    start = time.perf_counter()
    if arm in {"batch", "baseline-batch"}:
        rss = run(["neighbors-batch", "--manifest_tsv", str(manifest), *common],
                  sources[arm], diamond.parent)
    else:
        rss = max(run(["neighbors", "--focal_tsv", str(focal), "--out_file", str(out), *common],
                      sources[arm], diamond.parent) for focal, out in outputs)
    wall = time.perf_counter() - start
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = after.ru_utime - before.ru_utime + after.ru_stime - before.ru_stime
    hashes = {}
    for focal, out in outputs:
        family = focal.parent.name
        digest = hashlib.sha256(out.read_bytes()).hexdigest()
        if digest != archived[family]:
            raise ValueError(f"{arm} output differs for {family}")
        hashes[family] = digest
    return {"arm": arm, "wall": wall, "cpu": cpu, "rss": rss, "hashes": hashes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cohort", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("diamond", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--baseline-batch", action="store_true",
                        help="Compare the same batch command in both source trees")
    args = parser.parse_args()
    focals = sorted(args.cohort.glob("inputs/*/physical-focals.tsv"))
    if len(focals) != 158:
        raise ValueError("Expected 158 frozen families")
    selected = [focals[i * (len(focals) - 1) // 11] for i in range(12)]
    archived = {row["family"]: row["context"]["context_sha256"] for row in map(
        json.loads, (args.cohort / "results.jsonl").read_text().splitlines())}
    baseline_arm = "baseline-batch" if args.baseline_batch else "individual"
    sources = {baseline_arm: args.baseline, "batch": args.candidate}
    with tempfile.TemporaryDirectory(prefix="locuskit-batch-ab-") as directory:
        tmp = Path(directory)
        rounds = []
        for i in range(6):
            arms = list(sources) if i % 2 == 0 else list(reversed(sources))
            rounds.append({arm: measure(arm, selected, tmp / f"{i}-{arm}", args.cohort,
                                        args.diamond, sources, archived) for arm in arms})
        full = measure("batch", focals, tmp / "full", args.cohort, args.diamond, sources, archived)
    ratios = {key: statistics.median(r["batch"][key] / r[baseline_arm][key] for r in rounds[1:])
              for key in ("wall", "cpu", "rss")}
    args.output.write_text(json.dumps({"ratios": ratios, "rounds": rounds, "full": full}) + "\n")
    print(json.dumps({"ratios": ratios, "full_families": len(full["hashes"]),
                      "full_wall": full["wall"], "full_rss": full["rss"]}, indent=2))


if __name__ == "__main__":
    main()
