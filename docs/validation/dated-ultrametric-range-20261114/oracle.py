from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import sys
import time

work, before, after = map(Path, sys.argv[1:])
work.mkdir(parents=True, exist_ok=True)
rng = random.Random(5953217)
tolerance = Decimal("1e-8")
conditions = []

def build(tips, age):
    if len(tips) == 1:
        return tips[0], ()
    split = rng.randrange(1,len(tips))
    children = []
    for group in (tips[:split], tips[split:]):
        child_age = Decimal(0) if len(group) == 1 else age * Decimal(rng.randrange(20,74)) / 100
        children.append((age-child_age, build(group,child_age)))
    return "", tuple(children)

def change_tip(node, target, offset):
    label,children = node
    return label, tuple((length+offset if child[0]==target else length,
                         change_tip(child,target,offset)) for length,child in children)

def reference(node):
    _,children = node
    if not children:
        return [Decimal(0)], True
    paths=[]
    accepted=True
    for length,child in children:
        descendants,ok=reference(child)
        paths.extend(length+d for d in descendants)
        accepted &= ok
    low,high=min(paths),max(paths)
    return paths, accepted and high-low <= tolerance * max(1,high)

def encode(node, order):
    label, children = node
    if not children:
        return label
    children=list(children)
    if order == 1 or (order>=2 and rng.random() < .5):
        children.reverse()
    return "("+",".join(f"{encode(child,order)}:{length}" for length,child in children)+")"

for i in range(120):
    scale=(Decimal("1e-5"), Decimal("1"), Decimal("1e6"))[i%3]
    labels=[f"s{k}" for k in range(4+i%14)]
    tree=build(labels,scale)
    if i%4:
        delta=tolerance*max(1,scale)*(Decimal(".001") if i<60 else Decimal("2.7"))
        if i>=60 and i%5==0:
            for j,label in enumerate(labels):
                tree=change_tip(tree,label,delta*j/(len(labels)-1))
        else:
            tree=change_tip(tree,labels[0],delta)
    elif i>=60:
        tree=change_tip(tree,labels[-1],3*tolerance*max(1,scale))
    paths,ok=reference(tree)
    assert ok==(i<60)
    for order in range(4):
        conditions.append(dict(case=i, order=order, input=encode(tree,order)+";", allowed=ok,
                               height=float(max(paths))))

arm_outputs={}
resource=[]
input_bytes=("\n".join(r["input"] for r in conditions)+"\n").encode()
input_path=work/"oracle-input.txt"
input_path.write_bytes(input_bytes)
for repeat in range(6):
    for arm,executable in ((("before",before),("after",after)) if repeat%2==0 else (("after",after),("before",before))):
        started=time.monotonic()
        output=work/f"{arm}.txt"
        with input_path.open("rb") as inp, output.open("wb") as out:
            with subprocess.Popen([executable],stdin=inp,stdout=out) as child:
                _,status,u=os.wait4(child.pid,0)
                child.returncode=os.waitstatus_to_exitcode(status)
                wall=time.monotonic()-started
        assert child.returncode==0
        transcript=output.read_text().splitlines()
        assert arm_outputs.setdefault(arm,transcript)==transcript
        resource.append(dict(arm=arm,repeat=repeat,exit=child.returncode,wall=wall,
                             cpu=u.ru_utime+u.ru_stime,rss=u.ru_maxrss))

summary={}
for arm,outputs in arm_outputs.items():
    assert len(outputs)==len(conditions)
    errors=0
    for expected,observed in zip(conditions,outputs):
        expected[arm]=observed
        ok=observed.startswith("OK ")
        agree=(ok==expected["allowed"] and
               (not ok or abs(float(observed.split()[1])-expected["height"])<=1e-13*expected["height"]))
        errors += not agree
        if arm=="after":
            assert agree,expected
    summary[arm]=dict(cases=len(outputs),mismatches=errors,
                      accepted=sum(output.startswith("OK ") for output in outputs))
report=dict(summary=summary,input_sha256=hashlib.sha256(input_bytes).hexdigest(),conditions=conditions,resource=resource)
(work/"oracle-results.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(summary))
