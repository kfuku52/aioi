import gzip
import hashlib
import json
import os
from pathlib import Path
import platform
from random import Random
from statistics import median
import subprocess
import sys
from time import monotonic

work, baseline, candidate = map(Path, sys.argv[1:])
binaries = {"before": baseline, "after": candidate}


def fixture(rng, leaves, style, index, repeats):
    alphabet = ["'", '"', "α", "\\b", "🧬", "\t", "\n", "\x01", ":[x]", "plain"]
    labels = [f"taxon_{i:05d}_" + rng.choice(alphabet) for i in range(leaves)]
    rng.shuffle(labels)
    nodes = [(label, 0., []) for label in labels]

    def join(children):
        age = max(nodes[k][1] for k in children) + rng.choice((.125, .25, .5, 1., 2.))
        nodes.append((rng.choice(("", 'i"n', "名前", "\x0f")), age, children))
        return len(nodes)-1

    level = list(range(leaves))
    if style == "skewed":
        root = level[0]
        for tip in level[1:]:
            root = join([root, tip])
    elif style == "balanced":
        while len(level)>1:
            level = [join(level[i:i+2]) if i+1<len(level) else level[i]
                     for i in range(0,len(level),2)]
        root = level[0]
    else:
        while len(level)>1:
            arity = min(len(level), rng.randint(2, 4))
            children = rng.sample(level, arity)
            level = [k for k in level if k not in children]+[join(children)]
        root = level[0]
    order = list(range(len(nodes)))
    rng.shuffle(order)
    destination = {old: new for new, old in enumerate(order)}
    nodes = [(nodes[i][0],nodes[i][1],[destination[k] for k in nodes[i][2]]) for i in order]
    scale = 2.**rng.randrange(-10,11)
    stem = rng.choice((0, .0625, .5, 1, 2**-40))
    return {"nodes": nodes, "root": destination[root], "scale": scale,
            "stem": stem, "repeats": repeats, "index": index}


def serialize(case):
    nodes = case["nodes"]
    header = [len(nodes), case["root"], case["repeats"], case["scale"], case["stem"]]
    rows = [header] + [[age, label.encode().hex() or "-", len(c), *c] for label, age, c in nodes]
    return "".join(" ".join(map(str,row))+"\n" for row in rows)


def verify(case, output):
    data = json.loads(output)
    nodes = case["nodes"]

    def labels(i):
        label, _, children = nodes[i]
        return [label] if not children else sum((labels(k) for k in children), [])

    assert data["source"] == "fixture" and data["unit_label"] == "million years"
    assert data["stem_original"] == case["stem"]
    assert data["original_units_per_internal_unit"] == case["scale"]
    assert data["stem_internal"] == case["stem"]/case["scale"]
    height = nodes[case["root"]][1]
    assert data["epochs_original"] == [0, height, height+case["stem"]]
    assert len(data["node_ages"]) == len(nodes)
    for index, row in enumerate(data["node_ages"]):
        assert row["node_index"] == index and row["input_label"] == nodes[index][0]
        key = row["branch_id"]
        assert key.startswith("species:") and json.loads(key[8:]) == sorted(labels(index))
        assert row["age_original"] == nodes[index][1]
        assert row["age_internal"] == nodes[index][1]/case["scale"]


def run(arm, corpus, output):
    start = monotonic()
    with corpus.open("rb") as source, output.open("wb") as sink:
        with subprocess.Popen([binaries[arm]], stdin=source, stdout=sink) as process:
            _, status, usage = os.wait4(process.pid, 0)
            process.returncode = os.waitstatus_to_exitcode(status)
    assert process.returncode == 0
    wall = monotonic() - start
    return {"wall": wall, "cpu": usage.ru_utime + usage.ru_stime,
            "rss": usage.ru_maxrss, "exit": process.returncode,
            "sha256": hashlib.sha256(output.read_bytes()).hexdigest()}


rng = Random(22804019)
small = [fixture(rng, 1+i%64, "mixed", i, 1) for i in range(120)]
corpus = work / "independent-input.txt"
corpus.write_text("".join(map(serialize, small)))
out = {arm: work / f"{arm}.jsonl" for arm in binaries}
control = {arm: run(arm,corpus,out[arm]) for arm in binaries}
assert control["before"]["sha256"] == control["after"]["sha256"]
rows = out["after"].read_text().splitlines()
assert len(rows) == len(small)
for case, row in zip(small, rows):
    verify(case,row)
result = {"cases":len(small), "control":control, "platform":platform.platform(),
          "input_sha256":hashlib.sha256(corpus.read_bytes()).hexdigest(),
          "timing":{}}
for i, (style, tips, repeats) in enumerate((("balanced",256,160),("balanced",2048,14),
                                           ("skewed",480,18),("skewed",1536,2))):
    case = fixture(rng,tips,style,i,repeats)
    name = f"{style}-{tips}"
    batch = work / f"{name}.txt"
    batch.write_text(serialize(case))
    pairs = []
    for repeat in range(7):
        arms = tuple(binaries) if (i+repeat)%2==0 else tuple(reversed(binaries))
        measured = {arm:run(arm,batch,out[arm]) for arm in arms}
        assert measured["before"]["sha256"] == measured["after"]["sha256"]
        pairs.append(measured)
    ratios = {m: median(p["after"][m]/p["before"][m] for p in pairs[1:])
              for m in ("wall","cpu","rss")}
    result["timing"][name] = {"repeats":repeats,"pairs":pairs,"ratios":ratios}
    print(name, ratios, flush=True)
(work/"result.json.gz").write_bytes(gzip.compress(json.dumps(result).encode(),mtime=0))
assert all(row["ratios"]["cpu"]<= (.85 if name.startswith("skewed") else 1.05)
           and row["ratios"]["rss"]<= (.85 if name.startswith("skewed") else 1.08)
           for name,row in result["timing"].items())
