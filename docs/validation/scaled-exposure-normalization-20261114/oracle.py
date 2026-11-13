import hashlib
import json
import math
import os
from fractions import Fraction
from pathlib import Path
import random
import subprocess
import sys
import time

work, before, after = map(Path, sys.argv[1:])
rng = random.Random(73428001)
cases = []

def shape(tips, child_index):
    name = f"s{tips[0]}" if len(tips) == 1 else ""
    weight = None if child_index == 0 else rng.randrange(0, 32)
    if len(tips) == 1:
        return name, weight, ()
    split = rng.randrange(1, len(tips))
    return name, weight, (shape(tips[:split], 1), shape(tips[split:], 1))

def encode(node, exponent):
    name, weight, children = node
    stem = name if not children else "(" + ",".join(encode(c, exponent) for c in children) + ")"
    return stem if weight is None else stem + ":" + repr(math.ldexp(weight, exponent))

def weights(node, exponent):
    _, weight, children = node
    return [None if weight is None else Fraction.from_float(math.ldexp(weight, exponent))] + [
        weight for child in children for weight in weights(child, exponent)
    ]

def reference(values):
    branches = values[1:]
    if branches and sum(branches) == 0:
        return None
    return [1.0] + [float(weight * len(branches) / sum(branches)) for weight in branches]

for i in range(150):
    tree = shape(tuple(range(3 + i % 18)), 0)
    for scale, exponent in [('normal', -20), ('tiny', -1074 + i % 52), ('huge', 1018)]:
        cases.append(dict(group=scale, newick=encode(tree, exponent) + ";",
                          expected=reference(weights(tree, exponent))))
for newick, expected in [('A;', [1.0]), ('(A:0,B:0);', None), ('(A,B:2);', None)]:
    cases.append(dict(group='control', newick=newick, expected=expected))

input_bytes = ''.join(row['newick'] + '\n' for row in cases).encode()
(work / 'oracle-input.nwk').write_bytes(input_bytes)
outputs = {}
resources = []
for repeat in range(7):
    order = (('before', before), ('after', after))
    for arm, executable in (order if repeat % 2 == 0 else order[::-1]):
        with (work / 'oracle-input.nwk').open('rb') as inp, (work / f'{arm}.txt').open('wb') as out:
            start = time.monotonic()
            with subprocess.Popen([executable], stdin=inp, stdout=out) as child:
                _, status, usage = os.wait4(child.pid, 0)
                child.returncode = os.waitstatus_to_exitcode(status)
            elapsed = time.monotonic() - start
        assert child.returncode == 0
        transcript = (work / f'{arm}.txt').read_text().splitlines()
        assert len(transcript) == len(cases) and outputs.setdefault(arm, transcript) == transcript
        resources.append(dict(arm=arm, repeat=repeat, wall_seconds=elapsed,
                              cpu_seconds=usage.ru_utime + usage.ru_stime, peak_rss_bytes=usage.ru_maxrss))

summary = {}
for i, case in enumerate(cases):
    group = case['group']
    counts = summary.setdefault(group, {'cases': 0, 'before_mismatches': 0, 'after_mismatches': 0})
    counts['cases'] += 1
    for arm, rows in outputs.items():
        row = rows[i]
        case[arm] = row
        expected = case['expected']
        if expected is None:
            correct = row.startswith('ERROR 2 ')
        elif row.startswith('OK '):
            values = list(map(float, row.split()[1:]))
            correct = len(values) == len(expected) and all(
                math.isclose(x, y, rel_tol=2e-15, abs_tol=0.0) for x, y in zip(values, expected)
            )
        else:
            correct = False
        counts[f'{arm}_mismatches'] += not correct
        if arm == 'after':
            assert correct, case
    if group == 'normal':
        assert case['before'] == case['after'], case

(work / 'oracle-results.json').write_text(json.dumps(
    dict(summary=summary, input_sha256=hashlib.sha256(input_bytes).hexdigest(),
         cases=cases, resources=resources), indent=2) + '\n')
print(json.dumps(summary))
