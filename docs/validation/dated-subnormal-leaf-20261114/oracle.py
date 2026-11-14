from decimal import Decimal, localcontext
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import random
from statistics import median
import subprocess
import sys
from time import monotonic

work, before, after = map(Path, sys.argv[1:4])
rng = random.Random(int(sys.argv[4]) if len(sys.argv)>4 else 42626018)


def make_tree(labels, height):
    if len(labels) == 1:
        return labels[0], 0., ()
    split = rng.randrange(1, len(labels))
    return "", height, tuple(make_tree(group, height * rng.choice((.125, .25, .5)))
                             for group in (labels[:split], labels[split:]))


def newick(tree):
    name, height, children = tree
    if not children:
        return name
    return "(" + ",".join(f"{newick(child)}:{height-child[1]:.17g}"
                          for child in children) + ")"


def edges(tree, upper):
    name, height, children = tree
    descendants = {name: 0.} if not children else {}
    rows = []
    for child in children:
        leaves, branches = edges(child, height)
        descendants.update(leaves)
        rows.extend(branches)
    return {key: distance + upper - height for key, distance in descendants.items()}, rows + [
        (height, upper - height, descendants)]


def expected(tree, stem, loss, detections, target, origin):
    _, branches = edges(tree, tree[1] + stem)
    with localcontext() as ctx:
        ctx.prec = 65
        loss = Decimal.from_float(loss)
        volume = sum(Decimal.from_float(length) for _, length, _ in branches)
        mass = {leaf: Decimal(0) for leaf in detections}
        for height, length, descendants in branches:
            duration = Decimal.from_float(length)
            for leaf, distance in descendants.items():
                survival = (-loss * Decimal.from_float(distance)).exp()
                if origin == "uniform":
                    mass[leaf] += survival * (1 - (-loss * duration).exp()) / (loss * volume)
                elif height == tree[1] and (leaf in descendants):
                    mass[leaf] = survival
        weights = {leaf: Decimal.from_float(p) * mass[leaf] for leaf, p in detections.items()}
        # Intersections require two detections, even with correlated survival.
        # This bound holds for the probability of multiple detections under the same prior.
        detection = [Decimal.from_float(p) for p in detections.values()]
        joint_upper = sum(a*b for i, a in enumerate(detection) for b in detection[:i])
        normalizer = sum(weights.values())
        raw = weights[target]
        assert joint_upper / min(normalizer, raw) < Decimal("1e-280")
        return {"z": float(normalizer), "raw": float(raw.ln()),
                "correction": -float(normalizer.ln()), "conditional": float((raw/normalizer).ln())}


cases = []
for i in range(72):
    count = 1 + i % 8
    labels = [f"s{j}" for j in range(count)]
    rng.shuffle(labels)
    tree = make_tree(labels, 2.**rng.randrange(-4, 5))
    stem = (tree[1] or 1.) * rng.choice((.25, .5, 1., 2.))
    loss = rng.choice((.125, .25, .5, .75, 1.)) / (tree[1] or 1.)
    target = rng.choice(labels)
    control = i >= 60
    multipliers = {key: rng.choice((0, 1, 7, 31, 1024, 150000)) for key in labels}
    multipliers[target] = rng.choice((1, 7, 31, 1024, 150000, 2**40))
    detections = {key: (rng.uniform(.2, .95) if control else math.ldexp(value, -1074))
                  for key, value in multipliers.items()}
    birth, transfer = ((loss/2, loss/4) if control and i % 2 else (0, 0))
    for origin in ("uniform", "crown"):
        args = [newick(tree)+";", target+";", stem, origin, 1, birth, transfer, loss]
        args += [detections[key] for key in sorted(labels)]
        cases.append({"args": " ".join(map(str, args)), "origin": origin,
                      "expected": None if control else expected(tree, stem, loss, detections, target, origin)})

input_path = work / "oracle-input.txt"
input_path.write_text("".join(case["args"] + "\n" for case in cases))
times = {"before": [], "after": []}
transcripts = {}
for repeat in range(5):
    arms = [("before", before), ("after", after)]
    for arm, binary in (arms if repeat % 2 == 0 else reversed(arms)):
        with input_path.open("rb") as source, (work / (arm+".txt")).open("wb") as result:
            started = monotonic()
            with subprocess.Popen([binary], stdin=source, stdout=result) as process:
                _, status, usage = os.wait4(process.pid, 0)
                process.returncode = os.waitstatus_to_exitcode(status)
            elapsed = monotonic() - started
        assert process.returncode == 0
        times[arm].append({"wall": elapsed, "cpu": usage.ru_utime+usage.ru_stime,
                           "rss": usage.ru_maxrss, "exit": process.returncode})
        rows = (work / (arm+".txt")).read_text().splitlines()
        assert transcripts.setdefault(arm, rows) == rows and len(rows) == len(cases)

summary = {arm: {"analytic_matches": 0, "analytic_input_errors": 0,
                 "control_matches": 0, "max_log_error": 0., "max_z_min_sub_steps": 0.}
           for arm in transcripts}
for i, case in enumerate(cases):
    for arm, rows in transcripts.items():
        line = rows[i]
        case[arm] = line
        group = summary[arm]
        if case["expected"] is None:
            group["control_matches"] += line == transcripts["before"][i]
            continue
        if not line.startswith("OK "):
            group["analytic_input_errors"] += line.startswith("ERROR 2 ")
            continue
        values = dict(zip(("z", "raw", "conditional", "correction"), map(float, line.split()[1:])))
        errors = {key: abs(value - case["expected"][key]) for key, value in values.items()}
        likelihood_error = max(errors[key] for key in ("raw", "conditional", "correction"))
        z_error = errors["z"] / math.ldexp(1., -1074)
        group["analytic_matches"] += likelihood_error <= 1e-7 and z_error <= 1.
        group["max_log_error"] = max(group["max_log_error"], likelihood_error)
        group["max_z_min_sub_steps"] = max(group["max_z_min_sub_steps"], z_error)

report = {"summary": summary, "cases": cases, "resources": times,
          "inputs_sha256": hashlib.sha256(input_path.read_bytes()).hexdigest(),
          "timing_medians": {arm: {key: median(r[key] for r in runs) for key in ("wall", "cpu", "rss")}
                             for arm, runs in times.items()}}
(work / "oracle-results.json.gz").write_bytes(gzip.compress(json.dumps(report).encode(), mtime=0))
print(json.dumps({key: report[key] for key in ("summary", "timing_medians")}))
assert summary["after"]["analytic_matches"] == 120 and summary["after"]["control_matches"] == 24
