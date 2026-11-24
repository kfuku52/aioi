"""Run independent aioi inference commands in a bounded pool.

The manifest contains a jobs list. Each job supplies a unique family, a
positive cost estimate and an array of aioi infer arguments. The runner
assigns prefixes and thread counts. Inputs resolve from the working directory.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import re
import subprocess
import time


def read_jobs(path: Path) -> list[dict]:
    jobs = json.loads(path.read_text(encoding="utf-8"))["jobs"]
    if not isinstance(jobs, list) or not jobs:
        raise ValueError("The manifest must contain at least one job")
    seen = set()
    for job in jobs:
        label = job["family"]
        if not isinstance(label, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", label):
            raise ValueError(f"Invalid family name {label!r}")
        name = label.casefold()
        if name == "batch.json":
            raise ValueError(f"Reserved family name {label}")
        if name in seen:
            raise ValueError(f"Duplicate family {label}")
        seen.add(name)
        cost = job["estimated_cost"]
        if (isinstance(cost, bool) or not isinstance(cost, (int, float)) or cost <= 0
                or (isinstance(cost, float) and not math.isfinite(cost))):
            raise ValueError(f"Invalid cost estimate for {label}")
        args = job["args"]
        if not isinstance(args, list) or not args or not all(isinstance(value, str) for value in args):
            raise ValueError(f"Invalid infer arguments for {label}")
        if any(flag in args for flag in ("--threads", "--prefix")):
            raise ValueError(f"The runner assigns threads and prefixes for {label}")
    return jobs


def run_batch(binary: Path, jobs: list[dict], directory: Path, count: int, threads: int, order: str) -> dict:
    directory.mkdir(parents=True)
    if order == "largest-first":
        jobs = sorted(jobs, key=lambda job: -job["estimated_cost"])
    started = time.monotonic()

    def run(job):
        folder = directory / job["family"]
        folder.mkdir()
        command = [str(binary), "infer", *job["args"],
                   "--threads", str(threads), "--prefix", str(folder / "fit")]
        start = time.monotonic()
        with (folder / "stdout").open("w", encoding="utf-8") as stdout, (folder / "stderr").open("w", encoding="utf-8") as stderr:
            try:
                process = subprocess.run(command, stdout=stdout, stderr=stderr, check=False)
                code = process.returncode
            except OSError as error:
                stderr.write(str(error) + "\n")
                code = 125
        wall = time.monotonic() - start
        receipt = folder / "fit.run.json"
        info = dict(family=job["family"], command=command, exit_code=code,
                    started_seconds=start - started, elapsed_seconds=wall)
        if receipt.is_file():
            try:
                native = json.loads(receipt.read_text(encoding="utf-8"))
                info["status"] = native["status"]
                info["peak_rss_bytes"] = native.get("runtime", {}).get("peak_rss_bytes")
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
                info["receipt_error"] = str(error)
        elif code in (0, 6):
            info["receipt_error"] = "aioi returned without a run record"
        (folder / "job.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
        return info

    with ThreadPoolExecutor(max_workers=count) as pool:
        results = list(pool.map(run, jobs))
    summary = dict(order=order, worker_slots=count, threads_per_family=threads,
                   elapsed_seconds=time.monotonic() - started, jobs=results)
    (directory / "batch.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--aioi", type=Path, required=True)
    cli.add_argument("--manifest", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("--jobs", type=int, required=True)
    cli.add_argument("--threads", type=int, default=1)
    cli.add_argument("--order", choices=("largest-first", "fifo"), default="largest-first")
    opts = cli.parse_args()
    if opts.jobs <= 0 or opts.threads <= 0:
        cli.error("--jobs and --threads must be positive")
    try:
        binary = opts.aioi.resolve(strict=True)
        jobs = read_jobs(opts.manifest)
        result = run_batch(binary, jobs, opts.output.resolve(), opts.jobs, opts.threads, opts.order)
    except (ValueError, KeyError, TypeError, OSError) as error:
        cli.error(str(error))
    codes = {row["exit_code"] for row in result["jobs"]}
    if codes - {0, 6} or any("receipt_error" in row for row in result["jobs"]):
        return 1
    return 6 if 6 in codes else 0


if __name__ == "__main__":
    raise SystemExit(main())
