from pathlib import Path
import json
import os
import statistics
import subprocess
import sys
import time

work=Path(sys.argv[1])
arms=("before","after")
rows=[]
for i,(name,datatype,repeats) in enumerate((("independent-dna","dna",35),("independent-aa","aa",15))):
    for rep in range(6):
        for arm in arms if (i+rep)%2==0 else reversed(arms):
            start=time.monotonic()
            with subprocess.Popen([work/f"{arm}-probe",work/f"{name}.fa",str(repeats)],
                                  stdout=subprocess.PIPE) as child:
                _,code,usage=os.wait4(child.pid,0)
                child.returncode=os.waitstatus_to_exitcode(code)
                wall=time.monotonic()-start
                assert child.returncode==0
                digest,internal=child.stdout.read().decode().split()
            rows.append(dict(case=name,arm=arm,rep=rep,repeats=repeats,wall=wall,cpu=usage.ru_utime+usage.ru_stime,
                             rss=usage.ru_maxrss,checksum=digest,parse_wall=float(internal)))
summary={}
for name in ("independent-dna","independent-aa"):
    pair={(r["rep"],r["arm"]):r for r in rows if r["case"]==name}
    assert len({r["checksum"] for r in pair.values()})==1
    summary[name]={k:statistics.median(pair[i,"after"][k]/pair[i,"before"][k] for i in range(1,6))
                   for k in ("cpu","wall","rss","parse_wall")}
(work/"independent-results.json").write_text(json.dumps({"summary":summary,"rows":rows},indent=2)+"\n")
print(json.dumps(summary))
