import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import random
import subprocess
import sys
import time

work, before, after = map(Path, sys.argv[1:])
rng = random.Random(5308041)
cases = []

def shape(labels, age):
    if len(labels) == 1:
        return labels[0], 0.0, ()
    split = rng.randrange(1, len(labels))
    children = tuple(shape(subset, age * rng.choice((.125, .25, .5)))
                     for subset in (labels[:split], labels[split:]))
    return "", age, children

def encode(tree, lengths):
    label, age, children = tree
    if not children:
        return label
    return '(' + ','.join(
        encode(child, lengths) + (f':{age-child[1]:.17g}' if lengths else '')
        for child in children
    ) + ')'

def branches(tree):
    _, age, children = tree
    leaves = 0
    result = []
    for child in children:
        descendant, edges = branches(child)
        leaves += descendant
        result.extend(edges)
        result.append((age - child[1], descendant))
    return leaves if children else 1, result

def add(tree, stem, rho, origin, conditioned, rates, group):
    species = encode(tree, True) + ';'
    genes = encode(tree, False) + ';'
    text = ' '.join(map(str, (species, genes, stem, rho, origin, int(conditioned), *rates)))
    total, edges = branches(tree)
    expected = None
    if not any(rates):
        if origin == 'crown':
            z = 1 - (1-rho)**total
            raw = total * math.log(rho)
        else:
            volume = stem + math.fsum(length for length, _ in edges)
            z = (stem * (1 - (1-rho)**total) +
                 math.fsum(length * (1 - (1-rho)**descendants) for length, descendants in edges)) / volume
            raw = math.log(stem) - math.log(volume) + total * math.log(rho) if stem > 0 else -math.inf
        expected = [z, raw, raw - math.log(z) if conditioned else raw]
    cases.append(dict(group=group, args=text, expected=expected))

for index in range(36):
    tips = tuple(f's{j}' for j in range(2 + index % 7))
    crown = math.ldexp(1.0, rng.randrange(0, 10))
    tree = shape(tips, crown)
    stem = crown * math.ldexp(float(rng.randrange(1, 50000)), -1074)
    rho = rng.choice((.2, .45, .75, 1))
    for origin in ('crown', 'uniform'):
        for conditioned in (False, True):
            add(tree, stem, rho, origin, conditioned, (0, 0, 0), 'tiny')
for index in range(12):
    tree = shape(tuple(f's{j}' for j in range(2 + index % 4)), 1.0)
    stem = 0 if index % 2 == 0 else .5
    rates = (0., 0., 0.) if index < 6 else (.07, .04, .03)
    for origin in ('crown', 'uniform'):
        add(tree, stem, .65, origin, bool(index % 3), rates, 'control')

input_bytes = ''.join(case['args'] + '\n' for case in cases).encode()
(work / 'oracle-input.txt').write_bytes(input_bytes)
transcripts = {}
resources = []
for repeat in range(3):
    arms = [('before', before), ('after', after)]
    for arm, executable in (arms if repeat % 2 == 0 else arms[::-1]):
        with (work / 'oracle-input.txt').open('rb') as inp, (work / f'{arm}.txt').open('wb') as out:
            start = time.monotonic()
            with subprocess.Popen([executable], stdin=inp, stdout=out) as child:
                _, status, usage = os.wait4(child.pid, 0)
                child.returncode = os.waitstatus_to_exitcode(status)
            wall = time.monotonic() - start
        assert child.returncode == 0
        resources.append(dict(arm=arm, repeat=repeat, wall_seconds=wall,
            cpu_seconds=usage.ru_utime + usage.ru_stime, peak_rss_bytes=usage.ru_maxrss))
        rows = (work / f'{arm}.txt').read_text().splitlines()
        assert len(rows) == len(cases) and transcripts.setdefault(arm, rows) == rows

summary = {}
for index, case in enumerate(cases):
    counts = summary.setdefault(case['group'], dict(cases=0, before_mismatches=0, after_mismatches=0))
    counts['cases'] += 1
    for arm, rows in transcripts.items():
        observed = rows[index]
        case[arm] = observed
        expected = case['expected']
        if expected is None:
            continue
        correct = observed.startswith('OK ') and all(
            math.isclose(float(value), target, rel_tol=0, abs_tol=2e-12)
            for value, target in zip(observed.split()[1:], expected, strict=True))
        counts[f'{arm}_mismatches'] += not correct
        if arm == 'after':
            assert correct, case
    if case['group'] == 'control':
        assert case['before'] == case['after'], case
    if case['expected'] is not None:
        case['expected'] = [value if math.isfinite(value) else str(value) for value in case['expected']]
report = dict(summary=summary, input_sha256=hashlib.sha256(input_bytes).hexdigest(),
              resources=resources, cases=cases)
(work / 'oracle-results.json.gz').write_bytes(gzip.compress(json.dumps(report).encode(), mtime=0))
print(json.dumps(summary))
