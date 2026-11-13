import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
import time

base = Path(sys.argv[1])
arms = ("before-source", "after")
sizes = (0, 1, 55, 56, 63, 64, 65, 119, 120, 127, 128, 129, 65535, 65536, 65537,
         2**20, 16*2**20, 128*2**20)
block = bytes(range(256))*256
rows = []
for i, size in enumerate(sizes):
    source = base / f"{size}.bin"
    with source.open("wb") as stream:
        for _ in range(size//len(block)):
            stream.write(block)
        stream.write(block[:size%len(block)])
    expected = subprocess.check_output(["/usr/bin/shasum", "-a", "256", str(source)], text=True).split()[0]
    for rep in range(4):
        for arm in arms if (i+rep)%2==0 else reversed(arms):
            start = time.monotonic()
            with subprocess.Popen([base/arm, source], stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
                _, code, usage = os.wait4(child.pid, 0)
                child.returncode = os.waitstatus_to_exitcode(code)
                wall = time.monotonic()-start
                digest = child.stdout.read().decode().strip()
                assert child.returncode==0 and digest==expected, (size, arm, rep, digest, expected)
            rows.append({"size": size, "rep": rep, "arm": arm, "digest": digest, "status": "success",
                         "wall": wall, "cpu": usage.ru_utime+usage.ru_stime, "peak_rss": usage.ru_maxrss})
negative = {}
for arm in arms:
    invalid = subprocess.run([base/arm, base/"absent-file"], capture_output=True)
    assert invalid.returncode==1 and not invalid.stdout and invalid.stderr
    directory = subprocess.run([base/arm, base], capture_output=True)
    # Preserve separately for a file-type validation follow-up.
    negative[arm] = {"missing_exit": invalid.returncode, "directory_exit": directory.returncode}
(base/"rows.json").write_text(json.dumps(rows, indent=2)+"\n")
large = {}
for size in sizes[-2:]:
    observed = {(r["rep"],r["arm"]):r for r in rows if r["size"]==size and r["rep"]>0}
    large[size] = {
        metric: {
            "median_before": median(observed[rep, arms[0]][metric] for rep in (1,2,3)),
            "median_after": median(observed[rep, arms[1]][metric] for rep in (1,2,3)),
            "median_paired_ratio": median(observed[rep, arms[1]][metric]/observed[rep, arms[0]][metric]
                                          for rep in (1,2,3)),
        } for metric in ("cpu","wall","peak_rss")
    }
summary = {"host": platform.platform(), "success": len(rows), "sizes": len(sizes), "large": large,
           "negative_controls": negative}
(base/"summary.json").write_text(json.dumps(summary, indent=2)+"\n")
print(json.dumps(summary))
