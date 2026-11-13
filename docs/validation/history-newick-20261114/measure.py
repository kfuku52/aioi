import hashlib
import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import sys
import time

work = Path(sys.argv[1])
paths = {"before": work/"base/probe", "after": work/"probe"}
cases = ((64, 2500), (1024, 200), (4096, 60), (8192, 35))
records = {}

for n, rounds in cases:
    rng = random.Random(3816251+n)
    serial = 0
    def node(labels):
        global serial
        serial += 1
        index = serial
        if len(labels) == 1:
            label = labels[0]
        else:
            split = len(labels)//2 if n <= 1024 else rng.randint(max(1,len(labels)//4),max(1,3*len(labels)//4))
            label = "(" + node(labels[:split]) + "," + node(labels[split:]) + ")"
            if n > 1024 and index % 7 == 0:
                label += f"'internal ''{index} 東京'"
        if index % 13 != 0 or index == 1:
            label += ":" + repr(.01+rng.random()*.3)
        return label
    labels = [f"'taxon {i} ''α'" if n > 1024 and i%11==0 else f"sample_{i:06}_transcript"
              for i in range(n)]
    rng.shuffle(labels)
    p = work/f"tree-{n}.nwk"
    p.write_text(node(labels)+";\n")
    a,b=[subprocess.check_output([binary,p,"1"]) for binary in paths.values()]
    assert a==b
    obj=json.loads(a)
    records[n]={"sha256":hashlib.sha256(a.rstrip(b"\n")).hexdigest(),
                "newick_bytes":len(obj["gene_tree"].encode()),
                "input_sha256":hashlib.sha256(p.read_bytes()).hexdigest()}

rows=[]
for n, rounds in cases:
    p=work/f"tree-{n}.nwk"
    for rep in range(8):
        a=[]
        for arm in (list(paths) if rep % 2 == 0 else reversed(paths)):
            start=time.monotonic()
            with subprocess.Popen([paths[arm],p,str(rounds)],stdout=subprocess.PIPE) as child:
                _,code,u=os.wait4(child.pid,0)
                child.returncode=os.waitstatus_to_exitcode(code)
                wall=time.monotonic()-start
                a.append(child.stdout.read())
            assert child.returncode==0
            rows.append(dict(arm=arm,tips=n,rep=rep,wall=wall,cpu=u.ru_utime+u.ru_stime,rss=u.ru_maxrss))
        assert a[0]==a[1],(n,rep,a)
summary={}
for n,_ in cases:
    data={(r["rep"],r["arm"]):r for r in rows if r["tips"]==n}
    summary[n]={metric:statistics.median(data[i,"after"][metric]/data[i,"before"][metric] for i in range(1,8))
                for metric in ("wall","cpu","rss")}
(work/"serialization-results.json").write_text(json.dumps(dict(summary=summary,checks=records,rows=rows),indent=2)+"\n")
print(json.dumps(summary))
