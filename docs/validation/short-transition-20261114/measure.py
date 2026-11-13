import json
import os
from pathlib import Path
from statistics import median
import subprocess
import sys
import time

work=Path(sys.argv[1])
cases=(("LG",1e-10,40000),("WAG",1e-10,40000),("GTR",1e-10,300000),("LG",.12,30000))
arms=("before","after")
rows=[]
for i,(model,length,count) in enumerate(cases):
    for rep in range(6):
        for arm in arms if (rep+i)%2==0 else reversed(arms):
            t=time.monotonic()
            with subprocess.Popen([work/f"{arm}-probe",model,str(length),str(count)],stdout=subprocess.PIPE) as child:
                _,code,usage=os.wait4(child.pid,0)
                child.returncode=os.waitstatus_to_exitcode(code)
                wall=time.monotonic()-t
                assert child.returncode==0
                checksum,inside=child.stdout.read().decode().split()
            rows.append(dict(case=i,model=model,length=length,count=count,rep=rep,arm=arm,wall=wall,
                             cpu=usage.ru_utime+usage.ru_stime,rss=usage.ru_maxrss,checksum=checksum,inside=float(inside)))
summary={}
for i,(model,length,count) in enumerate(cases):
    group={(r["rep"],r["arm"]):r for r in rows if r["case"]==i}
    assert len({r["checksum"] for r in group.values()})==1
    summary[f"{model}/{length}"]={k:median(group[j,"after"][k]/group[j,"before"][k] for j in range(1,6))
                                 for k in ("cpu","wall","rss")}
(work/"paired-results.json").write_text(json.dumps(dict(summary=summary,rows=rows),indent=2)+"\n")
print(json.dumps(summary))
