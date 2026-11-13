import hashlib
import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import sys
import time

work=Path(sys.argv[1])
bins={"before":work/"base/probe","after":work/"probe"}
oracle={}
for arm,locale in (("before","classic"),("after","classic"),("after","grouped")):
    out=subprocess.check_output([bins[arm],locale,"check"])
    oracle[f"{arm}-{locale}"]={"lines":out.count(b"\n"),"sha256":hashlib.sha256(out).hexdigest()}
    if arm=="before":
        expected=out
    else:
        assert out==expected
rng=random.Random(1587361)
docs={"numeric20000":[rng.uniform(-1e140,1e140) for _ in range(20000)],
      "nested80000":[{"label":f"gene-{i}-枝","nodes":[rng.random(),-rng.random(),
                       {"time":rng.uniform(.0001,4.3),"log_score":rng.uniform(-99,0)}],
                       "valid":True} for i in range(20000)]}
for name,obj in docs.items():
    (work/f"{name}.json").write_text(json.dumps(obj,ensure_ascii=False))
rows=[]
for name in docs:
    for rep in range(8):
        expected=None
        for arm in (list(bins) if rep%2==0 else reversed(bins)):
            out=work/f"{arm}.out"
            start=time.monotonic()
            with out.open("wb") as stream,subprocess.Popen([bins[arm],work/f"{name}.json","6"],stdout=stream) as child:
                _,status,usage=os.wait4(child.pid,0)
                child.returncode=os.waitstatus_to_exitcode(status)
                wall=time.monotonic()-start
            assert child.returncode==0
            wire=out.read_bytes()
            if rep==0:
                assert json.loads(wire.splitlines()[0])==docs[name]
            checksum=hashlib.sha256(wire).hexdigest()
            if expected is not None:
                assert checksum==expected
            expected=checksum
            rows.append(dict(arm=arm,case=name,rep=rep,wall=wall,cpu=usage.ru_utime+usage.ru_stime,
                             rss=usage.ru_maxrss,checksum=checksum))
summary={}
for name in docs:
    p={(r["rep"],r["arm"]):r for r in rows if r["case"]==name}
    summary[name]={k:statistics.median(p[i,"after"][k]/p[i,"before"][k] for i in range(1,8))
                   for k in ("wall","cpu","rss")}
(work/"paired-results.json").write_text(json.dumps(dict(summary=summary,oracle=oracle,rows=rows),indent=2)+"\n")
print(json.dumps(dict(summary=summary,oracle=oracle)))
