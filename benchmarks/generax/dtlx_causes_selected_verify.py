"""Independent polynomial iteration for posthoc size-selected profiles.

This is a development diagnostic, not the native ascertainment model. It starts
at zero and iterates the full branching PGF, without using native extinction or
its coefficient linear solver, then replays the rooted tree through frozen CLI.
"""
import json
import math
from pathlib import Path

import numpy as np

from dtlx_causes_scores import evaluate, reroots
from dtlx_generate import dump
from trees import parse, summary

out = Path('benchmarks/results/dtlx-cause-diagnostics')
base = Path('benchmarks/results/dtlx-heldout')
data = {d['id']: d for d in json.loads((base / 'datasets.json').read_text())}
scan = [json.loads(s) for s in (out / 'six-scan.jsonl').read_text().splitlines()]
rankings = json.loads((out / 'six-rankings.json').read_text())


def independent_mass(text, p, maximum=22):
    nodes, root = parse(text)
    parent = {c: i for i, n in enumerate(nodes) for c in n['children']}

    def ancestor(i, j):
        while j in parent:
            j = parent[j]
            if i == j:
                return True
        return False

    recipients = [[j for j in range(len(nodes)) if i != j and
                   not ancestor(i, j) and not ancestor(j, i)]
                  for i in range(len(nodes))]
    f = np.zeros((len(nodes), maximum + 1))
    converged = None
    for iteration in range(2000):
        g = np.zeros_like(f)
        for i, n in enumerate(nodes):
            t = p['T'] if recipients[i] else 0
            den = 1 + p['D'] + t + p['L']
            g[i, 0] += p['L'] / den
            g[i] += p['D'] / den * np.convolve(f[i], f[i])[:maximum + 1]
            if t:
                mean = np.mean(f[recipients[i]], axis=0)
                g[i] += t / den * np.convolve(f[i], mean)[:maximum + 1]
            if n['children']:
                a, b = n['children']
                g[i] += np.convolve(f[a], f[b])[:maximum + 1] / den
            else:
                g[i, 1] += 1 / den  # complete detection
        if np.max(np.abs(g - f)) < 1e-15 and converged is None:
            converged = iteration
        f = g
        if converged is not None and iteration >= converged + 50:
            break
    else:
        raise AssertionError('independent count PGF failed to converge')
    return f.mean(axis=0), iteration + 1


R = lambda text: tuple(sorted(tuple(sorted(c)) for c in summary(parse(text))[1]))
checks = []
for item in rankings:
    if item['sites'] != 100 or 'size_selected' not in item['model']:
        continue
    winner = item['winner']
    row = next(r for r in scan if r['id'] == winner['id'])
    s = next(s for s in row['sequences'] if s['alignment'] == item['alignment'])
    text = next(t for t in reroots(s['tree']) if R(t) == R(winner['tree']))
    d = data[item['dataset']]
    folder = out / 'selected-replay' / item['dataset'] / item['model']
    folder.mkdir(parents=True, exist_ok=True)
    tree = folder / 'winner.nwk'
    tree.write_text(text + '\n')
    p = winner['parameters']
    mass, iterations = independent_mass((Path(d['directory']) / 'species.nwk').read_text(), p)
    z = float(sum(mass[6:23]))
    normalizer = -math.log1p(-float(mass[0]))
    record = evaluate(d, tree, dict(duplication=p['D'], transfer=p['T'], loss=p['L']),
                      p['eta'], folder, 'fresh')
    assert abs(record['scores']['log_ascertainment_correction'] - normalizer) < 1e-8
    unconditional = record['scores']['log_reconciliation'] - normalizer
    selected = unconditional - math.log(z)
    delta = abs(selected - winner['reconciliation'])
    assert delta < 1e-7, (item['dataset'], item['model'], delta)
    checks.append(dict(dataset=item['dataset'], model=item['model'],
                       parameters=p, count_range_probability=z, iterations=iterations,
                       independent_selected_reconciliation=selected, delta=delta))

result = dict(status='passed', checks=checks,
              maximum_selected_reconciliation_delta=max(c['delta'] for c in checks),
              scope='Independent truncated full-PGF iteration and native unconditional score replay. '
                    'High-loss boundary estimates remain a diagnostic limitation; '
                    'this does not certify global continuous optima or rate recovery.')
dump(out / 'selected-verification.json', result)
print(json.dumps({k: v for k, v in result.items() if k != 'checks'}, indent=2))
