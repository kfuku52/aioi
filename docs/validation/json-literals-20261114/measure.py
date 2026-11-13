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
cases = {
    "small": (120, 350),
    "development": (24000, 14),
    "independent-float": (12000, 16),
    "independent-status": (42000, 9)
}
for case, (n, _) in cases.items():
    rng = random.Random(414701+n)
    if case == "independent-float":
        doc = [{"scores": [rng.uniform(-9e8, 9e8), -1e-99*rng.random(), i, i % 17],
                "fitted": {"gap": rng.random(), "nonzero": i/57}} for i in range(n)]
    elif case == "independent-status":
        doc = [{"active": bool(i % 3), "id": "遺伝子-"+str(i),
                "states": [True, rng.choice([False, None]), {"exact": i % 5 == 1, "note": None}]}
               for i in range(n)]
    else:
        doc = [[i/11, True, False, None, {"x": i}] for i in range(n)]
    (work/f"{case}.json").write_text(json.dumps(doc, ensure_ascii=False))

edges = [
    "true", "false", "null", "", "t", "f", "n", "True", "truE", "nUlL", "truth", "truefalse",
    "null0", "false\nnull", "[false,0,null,true]", "[false null]", '{"x":true}',
    '{"x":fal}', '{"x":null,"x":true}', '{"x":false,}', "[null,]", "-0", "1e309", "1e-999",
    "01", "1e", "1e+3", "-.1", '"true"', '"\\ud834\\udd1e"', '"\\ud800"',
    '["\\u0000",false]', "["*129+"false"+"]"*129, "["*128+"null"+"]"*128
]
rng = random.Random(123971)
tokens = ["true", "false", "null", "nul", "fals", "tru", '"遺伝子"', "3e-5", "-0.0",
          "1.25", "01", "1e+", "1e309", '"\\q"', "truee", "[]", "{}", '{"z": null}']
for i in range(len(edges), 310):
    a, b = rng.choices(tokens, k=2)
    template = rng.choice(["[{},{}]", "{{\"a\":{},\"b\":{}}}", "{}\n{}", "[{} ,{}\n]", " {}\t{} "])
    edges.append(template.format(a,b))
checks = []
edge = work/"edge.json"
for value in edges:
    edge.write_text(value)
    outputs = [subprocess.check_output([executable, edge, "1"]) for executable in paths.values()]
    assert outputs[0] == outputs[1], (value, outputs)
    checks.append({"input": value, "output": outputs[0].decode()})

rows = []
for case, (n, rounds) in cases.items():
    for rep in range(8):
        for arm in (list(paths) if rep % 2 == 0 else reversed(paths)):
            start = time.monotonic()
            with subprocess.Popen([paths[arm], work/f"{case}.json", str(rounds)], stdout=subprocess.PIPE) as child:
                _, code, usage = os.wait4(child.pid, 0)
                child.returncode = os.waitstatus_to_exitcode(code)
                wall = time.monotonic()-start
                observed = child.stdout.read()
            assert child.returncode == 0 and observed == f"{n*rounds}\n".encode(), (case, arm, observed)
            rows.append(dict(case=case, arm=arm, rep=rep, wall=wall, cpu=usage.ru_utime+usage.ru_stime,
                             rss=usage.ru_maxrss, checksum=n*rounds))
summary = {}
for case in cases:
    data = {(r["rep"],r["arm"]):r for r in rows if r["case"]==case}
    summary[case] = {metric: statistics.median(data[i,"after"][metric]/data[i,"before"][metric] for i in range(1,8))
                     for metric in ("wall","cpu","rss")}
    with (work/f"{case}.json").open("rb") as stream:
        summary[case]["input_sha256"] = hashlib.sha256(stream.read()).hexdigest()
(work/"paired-results.json").write_text(json.dumps(dict(summary=summary,rows=rows),indent=2)+"\n")
(work/"edge-results.json").write_text(json.dumps(checks,ensure_ascii=False,indent=2)+"\n")
print(json.dumps(summary))
