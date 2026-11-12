"""Compare fresh batches on the same shared DIAMOND hit files."""

import argparse
import gzip
import json
import os
from pathlib import Path
import re
import statistics
import subprocess
import sys
import tempfile

from audit_fish_inputs import sha


def run(manifest, loci, hits, source, root, jobs, homology_option="--hits_tsv"):
    output_dir = root / "context"
    jobs_path = root / "jobs.tsv"
    root.mkdir()
    jobs_path.write_text(manifest.replace("profile/", "context/"))
    command = ["/usr/bin/time", "-lp", sys.executable, "-m", "locuskit", "neighbors-batch",
               "--manifest_tsv", jobs_path, "--loci_tsv", loci, homology_option, hits, "--window",
               "4", "--jobs", str(jobs)]
    if homology_option == "--hits_tsv":
        command.extend(("--evalue_cutoff", "0.01"))
    env = os.environ | {"PYTHONPATH": str(source)}
    try:
        result = subprocess.run(command, env=env, capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        row = {"status": "timeout"}
    else:
        if result.returncode:
            row = {"status": "failed", "stderr": result.stderr}
        else:
            timings = {key: float(re.search(rf"^{key}\s+(\d+\.\d+)$", result.stderr, re.M)[1])
                       for key in ("real", "user", "sys")}
            row = {"status": "success", "wall": timings["real"],
                   "cpu": timings["user"] + timings["sys"],
                   "rss": int(re.search(r"(\d+)\s+maximum resident set size", result.stderr)[1])}
    return row | {"hashes": {path.stem: sha(path) for path in output_dir.glob("*.tsv")}}


def panel(root, manifest, loci, hits, size, sources, homology_option="--hits_tsv"):
    manifest = manifest.read_text()
    expected = {Path(row.split("\t")[1]).stem for row in manifest.splitlines()[1:]}
    if len(expected) != size:
        raise ValueError(f"Wrong inventory in {hits}")
    pairs = []
    for index in range(6):
        order = ("baseline", "candidate") if index % 2 == 0 else ("candidate", "baseline")
        pair = {arm: run(manifest, loci, hits, sources[arm], root / f"{index}-{arm}", 1, homology_option)
                for arm in order}
        pairs.append(pair)
        print(size, index, {arm: {k: v for k, v in row.items() if k != "hashes"}
                            for arm, row in pair.items()}, flush=True)
    parallel = run(manifest, loci, hits, sources["candidate"], root / "parallel", 2, homology_option)
    reference = pairs[0]["baseline"]["hashes"]
    all_runs = [parallel, *(row for pair in pairs for row in pair.values())]
    valid = expected == reference.keys() and all(
        row["status"] == "success" and row["hashes"] == reference for row in all_runs)
    ratios = {key: statistics.median(pair["candidate"][key] / pair["baseline"][key]
                                    for pair in pairs[1:]) for key in ("wall", "cpu", "rss")} if valid else {}
    return {"ratios": ratios, "valid": valid, "pairs": pairs, "parallel": parallel,
            "hits_sha256": sha(hits), "loci_sha256": sha(loci)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("fish", "fish-loci", "yeast", "yeast-loci", "baseline", "candidate", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    sources = {"baseline": args.baseline.resolve(), "candidate": args.candidate.resolve()}
    panels = {"fish": (args.fish, args.fish_loci, 120), "yeast": (args.yeast, args.yeast_loci, 158)}
    results = {}
    with tempfile.TemporaryDirectory(prefix="locuskit-compare-hit-index-") as temp:
        for name, (source, loci, size) in panels.items():
            root = Path(temp) / name
            root.mkdir()
            results[name] = panel(root, source / "jobs.tsv", loci, source / "hits.tsv", size, sources)
    args.output.write_bytes(gzip.compress((json.dumps(results, sort_keys=True) + "\n").encode(),
                                          mtime=0))
    print({key: result["ratios"] for key, result in results.items()})


if __name__ == "__main__":
    main()
