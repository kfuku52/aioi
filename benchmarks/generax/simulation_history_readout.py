#!/usr/bin/env python3
"""Reaggregate frozen simulation evidence; never run inference or reuse its cache.

Sources live in the data checkout's ignored benchmarks/results directory. This
readout is descriptive and keeps cohorts, versions and timing dates separate.
"""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import statistics


METHODS = ('GeneRax_DL', 'GeneRax_DTL', 'aioi_DL', 'aioi_DTL', 'aioi_DTLX')
PAIRS = (('aioi_DL', 'GeneRax_DL'), ('aioi_DTL', 'GeneRax_DTL'),
         ('aioi_DTLX', 'GeneRax_DTL'), ('aioi_DTLX', 'aioi_DTL'))
RF = 'unrooted_rf_normalized'
EPS = 1e-12


def mean(values):
    values = list(values)
    return statistics.mean(values) if values else None


def cluster_mean(rows, value):
    groups = collections.defaultdict(list)
    for row in rows:
        groups[row['family']].append(value(row))
    return {family: mean(values) for family, values in sorted(groups.items())}


def summarize(rows):
    """Within-family average first; equal family weight, including contrasts."""
    assert rows and all(r['status'] == 'success' and r['metrics'] for r in rows)
    datasets = {r['dataset'] for r in rows}
    index = {(r['dataset'], r['method']): r for r in rows}
    assert len(index) == len(rows) == 5 * len(datasets)
    assert all((d, m) in index for d in datasets for m in METHODS)
    out = dict(inputs=len(datasets), families=len({r['family'] for r in rows}),
               methods={}, comparisons=[])
    for method in METHODS:
        subset = [r for r in rows if r['method'] == method]
        value = dict(rf=mean(cluster_mean(subset, lambda r: r['metrics'][RF]).values()),
                     rooted_rf=mean(cluster_mean(subset, lambda r: r['metrics']['rooted_rf_normalized']).values()),
                     root_correct=mean(cluster_mean(subset, lambda r: float(r['metrics']['root_correct'])).values()),
                     wall_seconds=mean(cluster_mean(subset, lambda r: r['wall_seconds']).values()),
                     peak_mib=mean(cluster_mean(subset, lambda r: r['process_peak_rss_bytes'] / 2**20).values()))
        out['methods'][method] = value
    for first, second in PAIRS:
        a = cluster_mean([r for r in rows if r['method'] == first], lambda r: r['metrics'][RF])
        b = cluster_mean([r for r in rows if r['method'] == second], lambda r: r['metrics'][RF])
        assert a.keys() == b.keys()
        differences = {f: a[f] - b[f] for f in a}
        delta = mean(differences.values())
        assert abs(delta - (out['methods'][first]['rf'] - out['methods'][second]['rf'])) < EPS
        out['comparisons'].append(dict(first=first, second=second, mean_delta=delta,
            better=sum(x < -EPS for x in differences.values()),
            equal=sum(abs(x) <= EPS for x in differences.values()),
            worse=sum(x > EPS for x in differences.values()),
            family_deltas=differences))
        assert sum(out['comparisons'][-1][k] for k in ('better', 'equal', 'worse')) == out['families']
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = args.data_root.resolve()
    sources = []

    def read(path):
        path = root / path
        raw = path.read_bytes()
        sources.append(dict(path=str(path.relative_to(root)), sha256=hashlib.sha256(raw).hexdigest()))
        return json.loads(raw)

    result = dict(schema='aioi-simulation-history-readout-1', date='2026-10-24',
        producer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        scope='Existing-data reaggregation only; no inference, new timing, product change or model selection.',
        method_order=METHODS, weighting='Each family equal weight after averaging its available common conditions.',
        comparison_sign='aioi minus reference; negative RF is better; EPS=1e-12.',
        strata='Exploratory descriptions, no causal size effects, significance tests or multiplicity claims.',
        timing='Historical dates/versions and shared-host observations remain separate; no causal speed ratios.',
        cohorts={})
    base = Path('benchmarks/results/generax-fig5-nig-portable-20261021/nig-evidence/completed-20261022')
    rows = read(base / 'results.json')
    protocol = read(base / 'protocol.json')
    verified = read(base / 'verification.json')
    prior = read(base / 'analysis.json')
    assert len(rows) == 1000 and verified['status'] == 'pass' and not verified['errors']
    assert collections.Counter(r['status'] for r in rows) == {'success': 998, 'failed': 2}
    meta = {d['id']: d for d in protocol['datasets']}
    assert len(meta) == 200 and len({r['key'] for r in rows}) == 1000
    common = sorted(f for f in {r['family'] for r in rows}
                    if sum(r['status'] == 'success' for r in rows if r['family'] == f) == 10)
    assert len(common) == 99 and set(common) == set(prior['common_family_ids'])
    fig = dict(planned=1000, independent_families=100, statuses=dict(verified['statuses']),
               complete_all10_families=99, models={}, paired_model_change={},
               published_intervals=prior['comparisons'],
               failures='Two original DTL failures in HBG512335_sim; separately repaired binary, not silently merged.')
    for model in ('LG+G4+I', 'WAG'):
        subset = [r for r in rows if r['family'] in common and meta[r['dataset']]['model'] == model]
        groups = dict(all99=subset,
            genes_le35=[r for r in subset if r['genes'] <= 35],
            genes_36_49=[r for r in subset if 36 <= r['genes'] <= 49],
            genes_ge50=[r for r in subset if r['genes'] >= 50],
            sites_lt200=[r for r in subset if r['sites'] < 200],
            sites_200_499=[r for r in subset if 200 <= r['sites'] <= 499],
            sites_ge500=[r for r in subset if r['sites'] >= 500],
            later_size_selected_three=[r for r in subset if r['family'] in
                ['fig5:HBG518924_sim', 'fig5:HBG553490_sim', 'fig5:HBG635315_sim']])
        fig['models'][model] = {name: summarize(data) for name, data in groups.items()}
        for method in METHODS:
            old = next(g['common_mean_RF'] for g in prior['groups'] if g['model'] == model and g['method'] == method)
            assert abs(old - fig['models'][model]['all99']['methods'][method]['rf']) < EPS
    for method in METHODS:
        ds = {f: next(r['metrics'][RF] for r in rows if r['family'] == f and r['method'] == method and meta[r['dataset']]['model'] == 'WAG')
                - next(r['metrics'][RF] for r in rows if r['family'] == f and r['method'] == method and meta[r['dataset']]['model'] == 'LG+G4+I') for f in common}
        fig['paired_model_change'][method] = dict(WAG_minus_LG_mean=mean(ds.values()),
            WAG_better=sum(v < -EPS for v in ds.values()), equal=sum(abs(v) <= EPS for v in ds.values()),
            WAG_worse=sum(v > EPS for v in ds.values()))
    repair = read(Path('docs/validation/fig5-subcritical-repair.json'))
    replacements = {r['original_failed_key']: r for r in repair['targeted_reruns']}
    assert len(replacements) == 2
    recovered = []
    for row in rows:
        if row['status'] == 'success':
            recovered.append(row)
        else:
            replacement = replacements[row['key']]
            assert replacement['status'] == 'success'
            assert replacement['model'] == meta[row['dataset']]['model']
            assert replacement['binary_sha256'] != replacement['original_failed_binary_sha256']
            recovered.append(dict(row, status='success', metrics=replacement['rf']))
    fig['repaired100_sensitivity'] = dict(
        scope='RF-only sensitivity: original998 successes plus2 targeted repairs using a separate binary/date. Original failures retained above. Not a homogeneous1000-run timing/version comparison.', models={})
    for model in ('LG+G4+I', 'WAG'):
        selected = [r for r in recovered if meta[r['dataset']]['model'] == model]
        fig['repaired100_sensitivity']['models'][model] = dict(families=100,
            methods={method: mean(r['metrics'][RF] for r in selected if r['method'] == method) for method in METHODS})
    result['cohorts']['fig5_historical'] = fig

    for panel in ('default', 'published'):
        base = Path('benchmarks/results/large-aa-full-20261023/final-two-mac-panels') / panel
        rows = read(base / 'results.json')
        protocol = read(base / 'protocol.json')
        prior_panel = read(base / 'summary.json')
        assert len(rows) == 560 and len({r['key'] for r in rows}) == 560
        assert all(r['status'] == 'success' for r in rows)
        data = dict(planned=560, statuses={'success': 560}, all=summarize(rows),
            suites={suite: summarize([r for r in rows if r['suite'] == suite]) for suite in ('DL', 'pure-X1', 'DTLX', 'MSC')},
            sites={str(s): summarize([r for r in rows if r['sites'] == s]) for s in (100, 500)})
        assert data['all']['families'] == 20 and data['all']['inputs'] == 112
        for old in prior_panel['methods']:
            assert abs(old['unrooted_rf_normalized'] - data['all']['methods'][old['method']]['rf']) < EPS
        result['cohorts']['current_DNA_' + panel] = data

    base = Path('benchmarks/results/substitution-robustness-20261018')
    rows = read(base / 'five/results.json')
    meta = {d['id']: d for d in read(base / 'five/protocol.json')['datasets']}
    read(base / 'verification.json')
    prior_blocks = read(base / 'complete-block-analysis.json')
    assert len(rows) == 1000 and collections.Counter(r['status'] for r in rows) == {'success': 999, 'failed': 1}
    assert len({r['key'] for r in rows}) == 1000
    assert not any(r['status'] in ('partial', 'timeout') for r in rows)
    all20 = collections.defaultdict(list)
    for row in rows:
        d = meta[row['dataset']]
        if d['generating_model'] == 'GTR+G4':
            all20[row['family'], row['sites']].append(row)
    complete = {key for key, block in all20.items() if len(block) == 20 and all(r['status'] == 'success' for r in block)}
    assert len(complete) == 39
    data = dict(planned=1000, statuses={'success': 999, 'failed': 1},
        common_all20_alignment_blocks=39, registered_complex_alignments=40, cells={},
        failure='Historical GTR relative-exchangeability bounds error in one DTLX run; no inferred tree or zero RF imputed.')
    for model in ('GTR+G4', 'GTR', 'JC+G4', 'JC'):
        data['cells'][model] = {}
        for length in (None, 100, 1000):
            subset = [r for r in rows if (r['family'], r['sites']) in complete
                      and meta[r['dataset']]['generating_model'] == 'GTR+G4'
                      and meta[r['dataset']]['model'] == model and (length is None or r['sites'] == length)]
            data['cells'][model][str(length)] = summarize(subset)
            for method in METHODS:
                old = next(c['rf'] for c in prior_blocks['cells'] if c['fitted'] == model and c['sites'] == length and c['method'] == method)
                assert abs(old - data['cells'][model][str(length)]['methods'][method]['rf']) < EPS
    result['cohorts']['historical_substitution_robustness'] = data
    context_paths = ('docs/generax_loss_profiles.md', 'docs/generax_likelihood_attribution.md',
        'docs/rate_boundary_evaluation.md', 'docs/dtlx_failure_causes.md',
        'docs/substitution_robustness_evaluation.md', 'docs/generax_fig5_nig_results.md',
        'docs/perturb_seed_size_validation.md')
    result['causal_context_sources'] = [dict(path=p, sha256=hashlib.sha256((root / p).read_bytes()).hexdigest()) for p in context_paths]
    result['sources'] = sources
    result['checks'] = dict(unique_keys_and_method_cartesian_product='pass',
        historical_fig5_means_reproduced='10/10 within1e-12',
        current_DNA_and_historical_complex_model_means_reproduced='10/10 and60/60 within1e-12',
        paired_delta_equals_difference_of_family_means='pass for every cell',
        wins_plus_ties_plus_losses_equals_independent_families='pass for every cell',
        missing_failure_preservation='original998/1000 AA and999/1000 complex-model runs retained; mixed-binary AA repair sensitivity explicitly separate',
        new_inference_or_timing_runs=0)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + '\n')
    print(json.dumps(dict(output=str(args.output), sources=len(sources), checks=result['checks']), ensure_ascii=False))


if __name__ == '__main__':
    main()
