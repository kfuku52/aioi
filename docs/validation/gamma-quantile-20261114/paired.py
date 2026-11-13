import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

work = Path(sys.argv[1])
rows = []
for j, (categories, rounds) in enumerate(((4, 10000), (32, 2000), (1024, 100))):
    for rep in range(6):
        for arm in (("before", "after") if (rep+j)%2==0 else ("after", "before")):
            start = time.monotonic()
            with subprocess.Popen([work/f"{arm}-probe", str(categories), str(rounds)],
                                  stdout=subprocess.PIPE) as child:
                _, code, usage = os.wait4(child.pid, 0)
                child.returncode = os.waitstatus_to_exitcode(code)
                wall = time.monotonic()-start
                checksum, internal = child.stdout.read().decode().split()
                assert child.returncode == 0
            rows.append({"categories":categories,"rounds":rounds,"rep":rep,"arm":arm,
                         "checksum":checksum,"internal":float(internal),"wall":wall,
                         "cpu":usage.ru_utime+usage.ru_stime,"rss":usage.ru_maxrss})
summary = {}
for n in (4,32,1024):
    pairs = {(r["rep"],r["arm"]):r for r in rows if r["categories"]==n}
    assert len({r["checksum"] for r in pairs.values()}) == 1
    summary[n] = {
        metric:statistics.median(pairs[j,"after"][metric]/pairs[j,"before"][metric] for j in range(1,6))
        for metric in ("cpu","wall","rss")
    }
(work/"paired-results.json").write_text(json.dumps({"summary":summary,"rows":rows},indent=2)+"\n")
print(json.dumps(summary))
