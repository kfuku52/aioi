"""Post-study sensitivity checks; leaves frozen inference and protocol intact."""
import json
from pathlib import Path

import numpy as np
from msc_search_study import BASE, ROOT, METHODS, check_frozen, dump, sha
from trees import parse, summary

check_frozen()
rows = json.loads((BASE / 'results.json').read_text())
report = {}
for n in [4, 8]:
    for sites in [100, 500]:
        group = [r for r in rows if r['species'] == n and r['sites'] == sites]
        pairs = {}
        for a, b in [('sum', 'max'), ('sum', 'sequence')]:
            values = []
            per_family = []
            for family in sorted({r['family'] for r in group}):
                delta = []
                for start in ['NJ', 'random']:
                    pair = {r['method']: r for r in group if r['family'] == family and r['start'] == start}
                    delta.append(pair[a]['metrics']['unrooted_rf_normalized'] - pair[b]['metrics']['unrooted_rf_normalized'])
                values.append(float(np.mean(delta)))
                per_family.append(dict(family=family, delta=values[-1]))
            values = np.array(values)
            rng = np.random.default_rng(2026101203)
            draws = values[rng.integers(0, len(values), size=(10000, len(values)))].mean(axis=1)
            pairs[a + '-' + b] = dict(independent_families=len(values), delta=float(values.mean()),
                pooled_family_CI95=[float(v) for v in np.quantile(draws, [.025, .975])], per_family=per_family)
        by_input = {}
        for r in group:
            by_input.setdefault(r['id'], {})[r['method']] = r
        exact_comparison = sum(summary(parse(r['sum']['tree']))[2] == summary(parse(r['max']['tree']))[2]
                               for r in by_input.values())
        starts = {}
        for method in METHODS:
            by_family = {}
            for r in group:
                if r['method'] == method:
                    by_family.setdefault(r['family'], {})[r['start']] = r
            starts[method] = dict(disagreeing_topologies=sum(summary(parse(r['NJ']['tree']))[2] != summary(parse(r['random']['tree']))[2]
                                                           for r in by_family.values()),
                maximum_start_objective_gap=max(abs(r['NJ']['record']['objective'] - r['random']['record']['objective'])
                                                for r in by_family.values()))
        report[f'{n}-species:n{sites}'] = dict(pairs=pairs, sum_max_same_unrooted_topology=exact_comparison,
            total_inputs=len(by_input), initial_start_sensitivity=starts)

record = dict(post_study_diagnostic=True, changes_to_frozen_inference=False,
    primary_CI='Prespecified stratified bootstrap; only two genealogies per shape/interval cell.',
    sensitivity_CI='Pooled genealogy bootstrap also allows the condition mixture to vary; avoids treating starts/sites as independent.',
    timing_caveat='Workstation observations, including process startup and final root diagnostics. Initial mathematical verification overlapped early four-tip runs; do not claim speed superiority from millisecond differences.',
    verification_helper_sha256=sha(ROOT / 'benchmarks/generax/msc_reference_verify.py'),
    audit_source_sha256=sha(Path(__file__)), results=report)
dump(ROOT / 'docs/validation/msc-search-study-sensitivity.json', record)
print(json.dumps({k: dict(CI=v['pairs']['sum-sequence']['pooled_family_CI95'], same_topology=v['sum_max_same_unrooted_topology'], starts=v['initial_start_sensitivity'])
                  for k, v in report.items()}, indent=2))
