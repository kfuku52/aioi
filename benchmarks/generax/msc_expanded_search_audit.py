"""Conservative post-comparison check for missed higher-scoring candidate trees.

Evaluate other methods' returned trees at each aioi fit's fixed final parameters.
Do not compare scores from different models or silently refit candidate roots.
"""
import json
import subprocess

from msc_comparison_expanded import ROOT, BASE, AIOI, frozen, dump, ENVIRONMENT

frozen()
rows = json.loads((BASE / 'results.json').read_text())
by_input = {}
for row in rows:
    by_input.setdefault(row['id'], {})[row['method']] = row
output = BASE / 'search-audit'
output.mkdir(exist_ok=True)
comparisons = []
for dataset, methods in by_input.items():
    for method in ['aioi_DTL', 'aioi_DTLX']:
        own = methods[method]
        if 'metrics' not in own:
            continue
        model = own['estimated_model']
        data = ROOT / own['directory']
        for comparator in ['sequence', 'MSC_sum', 'GeneRax_DTL']:
            other = methods[comparator]
            if 'metrics' not in other:
                continue
            record_path = output / f'{dataset}.{method}.{comparator}.json'
            if record_path.exists():
                comparisons.append(json.loads(record_path.read_text()))
                continue
            rates = output / 'rates.json'
            dump(rates, {k: model['dtl_parameters'][k] for k in ['duplication', 'transfer', 'loss']})
            cmd = [str(AIOI), 'evaluate', '--parameter-mode', 'fixed', '--datatype', 'dna', '--model', 'JC',
                '--species-tree', str(data / 'species.nwk'), '--gene-tree', str(ROOT / other['tree_path']),
                '--alignment', str(data / f'n{own["sites"]}.fasta'), '--mapping', str(data / 'mapping.tsv'),
                '--species-units', 'topology', '--dtl-mode', 'undated', '--reconciliation', model['reconciliation'],
                '--origin', model['origin']['mode'], '--ascertainment', model['ascertainment'], '--dtl-parameters', str(rates)]
            if method == 'aioi_DTLX':
                cmd += ['--x-rate', f'fixed:{model["eta"]:.17g}']
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=15, env=ENVIRONMENT)
            assert result.returncode in [0, 4], result.stderr
            fresh = json.loads(result.stdout)
            feasible = fresh['scores']['feasible']
            assert feasible == (result.returncode == 0)
            delta = fresh['scores']['objective_value'] - own['scores']['objective_value'] if feasible else None
            value = dict(dataset=dataset, family=own['family'], species=own['species'], sites=own['sites'],
                start=own['start'], model=method, own_execution_status=own['status'], candidate=comparator, feasible=feasible,
                objective_delta=delta, own_RF=own['metrics']['unrooted_rf_normalized'],
                candidate_RF=other['metrics']['unrooted_rf_normalized'], fixed_final_parameters=True,
                root_and_gene_branches_as_returned=True)
            dump(record_path, value)
            comparisons.append(value)

report = {}
for n in [4, 8]:
    for sites in [100, 500]:
        for method in ['aioi_DTL', 'aioi_DTLX']:
            subset = [c for c in comparisons if c['species'] == n and c['sites'] == sites and c['model'] == method]
            inputs = sorted({c['dataset'] for c in subset})
            misses = []
            for dataset in inputs:
                possible = [c for c in subset if c['dataset'] == dataset and c['feasible']]
                if not possible:
                    continue
                best = max(possible, key=lambda c: c['objective_delta'])
                if best['objective_delta'] > 1e-6:
                    misses.append(best)
            report[f'{n}-species:n{sites}:{method}'] = dict(inputs=len(inputs), candidate_evaluations=len(subset),
                infeasible_candidates=sum(not c['feasible'] for c in subset),
                inputs_with_better_fixed_parameter_candidate=len(misses),
                better_candidate_after_success=sum(c['own_execution_status'] == 'success' for c in misses),
                better_candidate_after_partial=sum(c['own_execution_status'] == 'partial' for c in misses),
                better_objective_and_lower_RF=sum(c['candidate_RF'] < c['own_RF'] for c in misses),
                better_objective_and_equal_RF=sum(c['candidate_RF'] == c['own_RF'] for c in misses),
                better_objective_and_higher_RF=sum(c['candidate_RF'] > c['own_RF'] for c in misses),
                maximum_objective_gain=max((c['objective_delta'] for c in misses), default=0))
record = dict(post_study_diagnostic=True, frozen_inference_changed=False, comparisons=len(comparisons),
    semantics='Lower bound on local-search misses: other returned roots/branches evaluated at own fitted parameters. No refitting/root scanning; absence of a higher score does not establish global optimality.',
    results=report)
dump(ROOT / 'docs/validation/msc-expanded-search-audit.json', record)
print(json.dumps(record, indent=2))
