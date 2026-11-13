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
binaries={"before":work/"base/probe","after":work/"probe"}
cases=((64,800),(1024,90),(4096,24),(8192,12),(440,25))
rows=[]
checks={}
for n,rounds in cases:
    rng=random.Random(n+70881)
    raw=[f"leaf_{i:05}_long_accession" for i in range(n)]
    if n>=4096 or n==440:
        raw=[s if i%7 else s+" '遺伝子\\ \"Q\"" for i,s in enumerate(raw)]
    rng.shuffle(raw)
    expected=[]
    def generate(names):
        idx=len(expected)
        expected.append(None)
        if len(names)==1:
            newick="'"+names[0].replace("'","''")+"'"
        else:
            cut=1 if n==440 else len(names)//2 if n<=1024 else rng.randint(max(1,len(names)//4),max(1,3*len(names)//4))
            newick="("+generate(names[:cut])+","+generate(names[cut:])+")"
        wire=json.dumps(sorted(names),ensure_ascii=False,separators=(",",":")).encode()
        expected[idx]="G:"+hashlib.sha256(wire).hexdigest()
        return newick
    path=work/f"tree-{n}.nwk"
    path.write_text(generate(raw)+";\n")
    outputs=[subprocess.check_output([b,path,"1"]) for b in binaries.values()]
    assert outputs[0]==outputs[1]==("\n".join(expected)+"\n").encode(), n
    checks[n]=dict(ids=len(expected),sha256=hashlib.sha256(outputs[0]).hexdigest(),
                   input_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    for rep in range(8):
        pair=[]
        for arm in (list(binaries) if rep%2==0 else reversed(binaries)):
            start=time.monotonic()
            with subprocess.Popen([binaries[arm],path,str(rounds)],stdout=subprocess.PIPE) as child:
                _,code,usage=os.wait4(child.pid,0)
                child.returncode=os.waitstatus_to_exitcode(code)
                wall=time.monotonic()-start
                pair.append(child.stdout.read())
            assert child.returncode==0
            rows.append(dict(tips=n,rep=rep,arm=arm,wall=wall,cpu=usage.ru_utime+usage.ru_stime,rss=usage.ru_maxrss))
        assert pair[0]==pair[1]
summary={}
for n,_ in cases:
    data={(r["rep"],r["arm"]):r for r in rows if r["tips"]==n}
    summary[n]={metric:statistics.median(data[i,"after"][metric]/data[i,"before"][metric] for i in range(1,8))
                for metric in ("wall","cpu","rss")}
(work/"paired-results.json").write_text(json.dumps(dict(summary=summary,checks=checks,rows=rows),indent=2)+"\n")
print(json.dumps(summary))
