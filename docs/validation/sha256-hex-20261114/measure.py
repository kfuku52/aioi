import hashlib
import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import sys
import time

root=Path(sys.argv[1])
binaries={"before":root/"base/probe","after":root/"probe"}
data=root/"inputs"
data.mkdir(exist_ok=True)
rng=random.Random(21378331)
lengths=[0,1,2,54,55,56,57,62,63,64,65,118,119,120,121,127,128,129,255,256,257,
         4095,4096,4097,65535,65536,65537,131071,131072,131073,2**20+1]
lengths.extend(rng.randrange(0,9000) for _ in range(96))
files=[]
expected=[]
for i,n in enumerate(lengths):
    path=data/f"bytes-{i:03d}.bin"
    raw=bytes(rng.randrange(0,256) for _ in range(n))
    path.write_bytes(raw)
    files.append(path)
    expected.append(hashlib.sha256(raw).hexdigest())
records={}
for arm,binary in binaries.items():
    for mode in ("classic","grouped"):
        output=subprocess.check_output([binary,mode,*files],text=True).splitlines()
        assert len(output)==len(expected)
        counts=[sum(left==e for left,e in zip((r.split()[i] for r in output),expected)) for i in (0,1)]
        records[f"{arm}-{mode}"]=dict(matches_memory=counts[0],matches_file=counts[1],
            transcript_sha256=hashlib.sha256(("\n".join(output)+"\n").encode()).hexdigest())
        if arm=="after" or mode=="classic":
            assert counts==[len(expected),len(expected)],(arm,mode,counts)

rows=[]
for case,repeats in (("short",1400),("mixed",1000),("large",18)):
    for rep in range(8):
        pair=[]
        for arm in (list(binaries) if rep%2==0 else reversed(binaries)):
            start=time.monotonic()
            with subprocess.Popen([binaries[arm],case,str(repeats)],stdout=subprocess.PIPE) as child:
                _,code,usage=os.wait4(child.pid,0)
                child.returncode=os.waitstatus_to_exitcode(code)
                wall=time.monotonic()-start
                checksum=int(child.stdout.read())
            assert child.returncode==0
            rows.append(dict(case=case,arm=arm,rep=rep,wall=wall,cpu=usage.ru_utime+usage.ru_stime,
                             rss=usage.ru_maxrss,checksum=checksum))
            pair.append(checksum)
        assert pair[0]==pair[1],(case,rep)
summary={}
for case in ("short","mixed","large"):
    lookup={(r["rep"],r["arm"]):r for r in rows if r["case"]==case}
    summary[case]={metric:statistics.median(lookup[i,"after"][metric]/lookup[i,"before"][metric] for i in range(1,8))
                   for metric in ("wall","cpu","rss")}
(root/"paired-results.json").write_text(json.dumps(dict(summary=summary,rows=rows,locale_checks=records,
    corpus=[{"length":n,"sha256":sha} for n,sha in zip(lengths,expected)]),indent=2)+"\n")
print(json.dumps(dict(summary=summary,records=records,corpus=len(files))))
