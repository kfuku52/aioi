import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

work=Path(sys.argv[1])
arms=("before","after")
fixtures=[
    b"",b"abc",b"\xef\xbb\xbf",b"\xef\xbb\xbfabc",
    b"\xef\xbb",b"abc\x00z",b"\xf0\x90\x80\x80",b"\xf4\x90\x80\x80",
    b"\xc0\x80",b"\xed\xa0\x80",b"\xff",
    b"a"*65535+"植物".encode(),b"a"*65536,b"a"*65537,b"a"*65535+b"\xc2",
    b"a"*131071+b"\x00",b"\xef\xbb\xbf"+b"a"*131072,b"a\r\nb\n\t"
]
results={}
def behavior(arm,path):
    r=subprocess.run([work/f"{arm}-probe",path,"1"],capture_output=True,timeout=10)
    return r.returncode,r.stdout.split()[:1],r.stderr
for data in fixtures:
    path=work/"corpus.txt"
    path.write_bytes(data)
    values=[behavior(arm,path) for arm in arms]
    assert values[0]==values[1],(len(data),values)
    status="success" if values[0][0]==0 else "rejected"
    results[status]=results.get(status,0)+1
assert all(behavior(arm,work/"missing.txt")[0]==1 for arm in arms)
fifodata=b"\xef\xbb\xbf"+b"a"*65533+"植物".encode()
regular=work/"fifo-reference.txt"
regular.write_bytes(fifodata)
fifo=work/"pipe"
os.mkfifo(fifo)
def send():
    with fifo.open("wb",buffering=0) as out:
        out.write(fifodata[:4])
        time.sleep(.025)
        out.write(fifodata[4:32767])
        time.sleep(.025)
        out.write(fifodata[32767:])
for arm in arms:
    writer=threading.Thread(target=send,daemon=True)
    writer.start()
    assert behavior(arm,fifo)==behavior(arm,regular)
    writer.join(3)
    assert not writer.is_alive()
fifo.unlink()
(work/"corpus-summary.json").write_text(json.dumps(results|{"missing":2,"fifo":2},indent=2)+"\n")
print(results)
