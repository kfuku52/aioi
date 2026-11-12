"""Compare two LOCUSKIT source trees on the same macOS context commands."""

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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cohort", type=Path)
    parser.add_argument("baseline_src", type=Path)
    parser.add_argument("candidate_src", type=Path)
    parser.add_argument("diamond", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    candidates = sorted(args.cohort.glob("inputs/*/physical-focals.tsv"))
    if len(candidates) != 158:
        parser.error(f"expected the frozen 158-family cohort, found {len(candidates)}")
    focals = [candidates[i * (len(candidates) - 1) // 11] for i in range(12)]
    loci = args.cohort / "yeast/loci.tsv"
    proteins = args.cohort / "yeast/proteins.faa"
    archived = {
        row["family"]: row["context"]["context_sha256"]
        for line in (args.cohort / "results.jsonl").read_text().splitlines()
        if (row := json.loads(line))["context"]["status"] == "success"
    }
    sources = {"baseline": args.baseline_src, "candidate": args.candidate_src}
    rows = []
    with tempfile.TemporaryDirectory(prefix="locuskit-context-ab-") as directory:
        output = Path(directory) / "context.tsv"
        for index, focal in enumerate(focals):
            family = focal.parent.name
            command = [
                "/usr/bin/time", "-l", sys.executable, "-m", "locuskit", "neighbors",
                "--loci_tsv", str(loci), "--focal_tsv", str(focal), "--window", "4",
                "--out_file", str(output), "--protein_fasta", str(proteins),
                "--threads", "1", "--evalue_cutoff", "0.01",
            ]
            for repeat in range(4):
                order = list(sources) if (index + repeat) % 2 == 0 else list(reversed(sources))
                for arm in order:
                    env = os.environ | {
                        "PYTHONPATH": str(sources[arm]),
                        "PATH": f"{args.diamond.parent}{os.pathsep}{os.environ['PATH']}",
                    }
                    output.unlink(missing_ok=True)
                    cpu_before = resource.getrusage(resource.RUSAGE_CHILDREN)
                    start = time.perf_counter()
                    result = subprocess.run(command, env=env, capture_output=True, text=True,
                                            check=True, timeout=180)
                    wall = time.perf_counter() - start
                    cpu_after = resource.getrusage(resource.RUSAGE_CHILDREN)
                    cpu = (cpu_after.ru_utime - cpu_before.ru_utime
                           + cpu_after.ru_stime - cpu_before.ru_stime)
                    rss = int(re.search(r"(\d+)\s+maximum resident set size", result.stderr)[1])
                    digest = hashlib.sha256(output.read_bytes()).hexdigest()
                    if digest != archived[family]:
                        raise ValueError(f"{family} {arm}: differs from archived context")
                    rows.append({"family": family, "repeat": repeat, "arm": arm,
                                 "wall": wall, "cpu": cpu, "rss": rss, "sha256": digest})
    ratios = {}
    paired = {(row["family"], row["repeat"], row["arm"]): row for row in rows}
    for metric in ("wall", "cpu", "rss"):
        ratios[metric] = statistics.median(
            statistics.median(
                paired[focal.parent.name, repeat, "candidate"][metric]
                / paired[focal.parent.name, repeat, "baseline"][metric]
                for repeat in range(1, 4)
            ) for focal in focals
        )
    args.report.write_text(json.dumps({"ratios": ratios, "rows": rows}, indent=2) + "\n")
    print(json.dumps(ratios, indent=2))


if __name__ == "__main__":
    main()
