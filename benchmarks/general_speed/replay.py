import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import threading
import time

p = argparse.ArgumentParser()
p.add_argument("work", type=Path)
p.add_argument("candidate", type=Path)
p.add_argument("output", type=Path)
p.add_argument("--quick", action="store_true")
p.add_argument("--large", action="store_true")
p.add_argument("--repeats", type=int, default=3)
p.add_argument("--workers", type=int, default=3)
a = p.parse_args()
a.output.mkdir()


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def data(p):
    return json.loads(p.read_text())


def timed(argv, directory):
    directory.mkdir(parents=True)
    env = os.environ | dict.fromkeys(
        ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"), "1"
    )
    with (
        (directory / "stdout").open("wb") as out,
        (directory / "stderr").open("wb") as err,
    ):
        t = time.monotonic()
        child = subprocess.Popen(argv, stdout=out, stderr=err, env=env)
        timer = threading.Timer(180, child.kill)
        timer.start()
        try:
            _, status, usage = os.wait4(child.pid, 0)
            child.returncode = os.waitstatus_to_exitcode(status)
        finally:
            timer.cancel()
        return {
            "exit": child.returncode,
            "wall": time.monotonic() - t,
            "cpu": usage.ru_utime + usage.ru_stime,
            "rss": int(usage.ru_maxrss)
            * (1 if platform.system() == "Darwin" else 1024),
            "argv": argv,
        }


def measure(cell):
    i, key, args = cell
    times = []
    for j in range(a.repeats):
        pair = {}
        for version in ("before", "after") if (i + j) % 2 == 0 else ("after", "before"):
            root = a.work / "base" if version == "before" else a.candidate
            folder = a.output / key / f"{j}-{version}"
            cmd = args.copy()
            if a.large:
                cmd = [str(root / "large-probe"), *cmd]
            else:
                cmd[0] = str(root / "aioi")
                cmd[cmd.index("--prefix") + 1] = str(folder / "aioi")
            run = timed(cmd, folder)
            if a.large:
                run["science"] = (folder / "stdout").read_text()
            elif (folder / "aioi.run.json").is_file():
                d = data(folder / "aioi.run.json")
                run["science"] = {
                    k: d.get(k)
                    for k in (
                        "status",
                        "scores",
                        "search",
                        "model",
                        "reconciliation_state_sha256",
                        "event_inference",
                    )
                }
                run["science"]["history"] = d.get("outputs", {}).get(
                    "reconciliation_document"
                )
                for field in ("gene_tree.nwk", "search.jsonl"):
                    run["science"][field] = sha(folder / ("aioi." + field))
            pair[version] = run
        pair["exact"] = (
            pair["before"].get("science") == pair["after"].get("science")
            and "science" in pair["before"]
            and pair["before"]["exit"] == pair["after"]["exit"]
        )
        times.append(pair)
        print(
            key,
            j,
            [round(pair[v]["cpu"], 3) for v in ("before", "after")],
            pair["exact"],
            flush=True,
        )
    return {"case": key, "pairs": times}


if a.large:
    workloads = [("JC", 512), ("GTR+G4+I", 1536), ("LG+G4+I", 768), ("WAG+G8+I", 1056)]
    cases = {m: [str(1000), str(s), m, "balanced", "2026111101"] for m, s in workloads}
else:
    cases = data(a.work / "profile-cases.json")
    if a.quick:
        cases = {
            k: v
            for k, v in cases.items()
            if k.startswith(
                (
                    "gamma-012",
                    "free-002",
                    "inside:pure-00",
                    "free_invariant-068",
                    "CYP81Q_G4",
                )
            )
        }
with (
    ThreadPoolExecutor(max_workers=a.workers) as pool,
    (a.output / "rows.jsonl").open("w", buffering=1) as f,
):
    for row in pool.map(measure, ((i, k, v) for i, (k, v) in enumerate(cases.items()))):
        f.write(json.dumps(row) + "\n")
rows = list(map(json.loads, (a.output / "rows.jsonl").read_text().splitlines()))


def reduce(pairs):
    return {
        "pairs": len(pairs),
        "exact": sum(r["exact"] for r in pairs),
        "status": {
            v: dict(Counter(str(p[v]["exit"]) for p in pairs))
            for v in ("before", "after")
        },
        "ratios": {
            k: median(
                p["after"][k] / p["before"][k] for p in pairs if p["before"][k] > 0
            )
            for k in ("cpu", "wall", "rss")
        },
    }


result = {
    "host": platform.platform(),
    "before": sha(a.work / "base/aioi"),
    "after": sha(a.candidate / "aioi"),
    "all": reduce([p for r in rows for p in r["pairs"]]),
    "cases": {r["case"]: reduce(r["pairs"]) for r in rows},
}
if a.large and a.repeats > 1:
    result["probe_sha256"] = {
        "before": sha(a.work / "base/large-probe"),
        "after": sha(a.candidate / "large-probe"),
    }
    result["excluding_warmup"] = {r["case"]: reduce(r["pairs"][1:]) for r in rows}
(a.output / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
