import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

work,candidate=map(Path,sys.argv[1:])
binaries={"before":work/"base/aioi","after":candidate}
rows=[]
def run(arm, n, rep, mad, profiled=False):
    p=work/f"n{n}"
    cmd=[binaries[arm],"evaluate","--species-tree",p/"S.nwk","--gene-tree",p/"G.nwk",
         "--alignment",p/"A.fasta","--mapping",p/"M.tsv","--datatype","dna","--model","JC",
         "--reconciliation","DL","--parameter-mode","fixed","--dtl-parameters",p/"rates.json"]
    if mad: cmd.append("--mad-rooting")
    if profiled:
        cmd+=["--profile-timing",work/f"{arm}-profile-{n}.json"]
    output=work/f"{arm}-{n}-{rep}-{int(mad)}.json"
    start=time.monotonic()
    with output.open("wb") as stream, subprocess.Popen(cmd,stdout=stream) as child:
        _,code,usage=os.wait4(child.pid,0)
        child.returncode=os.waitstatus_to_exitcode(code)
        wall=time.monotonic()-start
    assert child.returncode==0, (arm,n,rep)
    doc=json.loads(output.read_bytes())
    data={key:doc[key] for key in ("scores","model","search","reconciliation_state","outputs","root_support")}
    root=data["root_support"]
    assert len(root["roots"])==max(1,2*n-3) and sum(r["returned_root"] for r in root["roots"])==1
    metrics=dict(case=n,rep=rep,arm=arm,wall=wall,cpu=usage.ru_utime+usage.ru_stime,rss=usage.ru_maxrss)
    if n>24 or not mad:
        output.unlink()
    return data,metrics
for i,n in enumerate((24,256,512)):
    for rep in range(6):
        data={}
        for arm in ("before","after") if (i+rep)%2==0 else ("after","before"):
            data[arm],m=run(arm,n,rep,False)
            rows.append(m)
        assert data["before"]==data["after"],(n,rep)
for n,mad in ((1,False),(24,True)):
    data={arm:run(arm,n,0,mad)[0] for arm in binaries}
    assert data["before"]==data["after"],(n,mad)
for arm in binaries:
    run(arm,512,9,False,profiled=True)
summary={}
for n in (24,256,512):
    pair={(r["rep"],r["arm"]):r for r in rows if r["case"]==n}
    summary[n]={k:statistics.median(pair[j,"after"][k]/pair[j,"before"][k] for j in range(1,6))
                for k in ("cpu","wall","rss")}
(work/"paired-results.json").write_text(json.dumps({"summary":summary,"rows":rows},indent=2)+"\n")
print(json.dumps(summary))
