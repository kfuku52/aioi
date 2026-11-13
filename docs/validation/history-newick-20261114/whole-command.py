import hashlib
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

work, candidate=map(Path,sys.argv[1:])
binaries={"before":work/"base/aioi","after":candidate}
metrics=("wall","cpu","rss")
sizes=(64,1024,4096,8192)
rows=[]
profiles={}

def run(arm,n,rep,profile=False):
    p=work/f"n{n}"
    cmd=[binaries[arm],"evaluate","--species-tree",p/"S.nwk","--gene-tree",p/"G.nwk",
         "--alignment",p/"A.fasta","--mapping",p/"M.tsv","--datatype","dna","--model","JC",
         "--reconciliation","DL","--parameter-mode","fixed","--dtl-parameters",p/"rates.json",
         "--root-support","off"]
    if profile:
        profile_path=work/f"profile-{arm}-{n}.json"
        cmd+=["--profile-timing",profile_path]
    output=work/f"{arm}-out.json"
    start=time.monotonic()
    with output.open("wb") as out, subprocess.Popen(cmd,stdout=out) as child:
        _,code,usage=os.wait4(child.pid,0)
        child.returncode=os.waitstatus_to_exitcode(code)
        wall=time.monotonic()-start
    assert child.returncode==0,(arm,n,rep)
    raw=output.read_bytes()
    doc=json.loads(raw)
    state=raw.split(b',"reconciliation_state":',1)[1].rsplit(b',"reconciliation_state_sha256":',1)[0]
    digest=hashlib.sha256(state).hexdigest()
    assert doc["reconciliation_state_sha256"]==digest
    fields=("status","scores","model","search","outputs","inputs","root_support","reconciliation_state_sha256")
    scientific={field:doc[field] for field in fields}
    if profile:
        phases=json.loads(profile_path.read_text())["phases"]
        profiles[f"{arm}-{n}"]={k:phases[k]["inclusive_seconds"] for k in ("run","output","input_validation")}
    return (scientific,state),dict(tips=n,arm=arm,rep=rep,wall=wall,cpu=usage.ru_utime+usage.ru_stime,
                                   rss=usage.ru_maxrss,state_bytes=len(state),state_sha256=digest)

for i,n in enumerate(sizes):
    for rep in range(8):
        values={}
        for arm in ("before","after") if (i+rep)%2==0 else ("after","before"):
            values[arm],row=run(arm,n,rep)
            rows.append(row)
        assert values["before"]==values["after"],(n,rep)
for arm in binaries:
    run(arm,8192,0,True)
summary={}
for n in sizes:
    p={(r["rep"],r["arm"]):r for r in rows if r["tips"]==n}
    summary[n]={
        k:{"before":statistics.median(p[i,"before"][k] for i in range(1,8)),
           "after":statistics.median(p[i,"after"][k] for i in range(1,8)),
           "ratio":statistics.median(p[i,"after"][k]/p[i,"before"][k] for i in range(1,8))}
        for k in metrics
    }
(work/"whole-command-results.json").write_text(json.dumps(dict(summary=summary,profiles=profiles,rows=rows),indent=2)+"\n")
print(json.dumps(dict(summary=summary,profiles=profiles)))
