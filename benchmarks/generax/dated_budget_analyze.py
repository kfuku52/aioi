"""Paired budget effects with explicit missing-output and completion denominators."""
import argparse
import collections
import csv
import json
import math
from pathlib import Path
import statistics

from dated_budget_ladder import CAPS, METHODS, dump, read
from dated_expanded_analyze import avg, interval, median, summary
from fair_compare import sha

STATUSES = ('success', 'partial', 'failed', 'timeout', 'late', 'missing')


def completed(row):
    return row['status'] == 'success' and row.get('stop_reason') == 'no-improving-tested-move'


def complete_boundary(row):
    init = row.get('dtlx_initialization')
    return completed(row) and (init is None or init['boundary_stop_reason'] == 'no-improving-tested-move')


def aggregate(rows):
    result = summary(rows, len(rows))
    emitted = [r for r in rows if r['metrics'] is not None]
    result.update(completed=sum(completed(r) for r in rows),
                  completed_including_DTLX_boundary=sum(complete_boundary(r) for r in rows),
                  completion_rate=sum(completed(r) for r in rows) / len(rows),
                  stop_reasons=dict(collections.Counter(r.get('stop_reason') for r in emitted)),
                  total_wall_seconds=sum(r['wall_seconds'] for r in rows),
                  total_cpu_seconds=sum(r.get('cpu_seconds', 0) for r in rows),
                  evaluations_median=median([r['evaluations'] for r in emitted]),
                  evaluations_sum=sum(r['evaluations'] for r in emitted),
                  positive_start_attempts=sum(bool((r.get('dtlx_initialization') or {}).get('positive_start_evaluations')) for r in emitted),
                  positive_start_improvements=sum(bool((r.get('dtlx_initialization') or {}).get('positive_start_improved')) for r in emitted),
                  boundary_incomplete_outputs=sum(bool(r.get('dtlx_initialization')) and r['dtlx_initialization']['boundary_stop_reason'] != 'no-improving-tested-move' for r in emitted),
                  eta_zero=sum(r.get('eta') is not None and r['eta'] <= 1e-5 for r in emitted),
                  eta_positive=sum((r.get('eta') or 0) > 1e-5 for r in emitted),
                  rounds_median=median([r['search']['rounds'] for r in emitted]),
                  root_candidates_median=median([r['search']['root_candidates'] for r in emitted]),
                  topology_candidates_median=median([r['search']['topology_candidates'] for r in emitted]))
    result['parameter_fit_trace_stages'] = sum(r['parameter_fit_trace_stages'] for r in emitted)
    result['outputs_without_parameter_fit_trace_stage'] = sum(r['parameter_fit_trace_stages'] == 0 for r in emitted)
    return result


def paired(low, high, same_model=True):
    a, b = ({r['family']: r for r in side} for side in (low, high))
    assert a.keys() == b.keys()
    eligible = len(a)
    pairs = [(a[f], b[f]) for f in a if a[f]['metrics'] is not None and b[f]['metrics'] is not None]
    rf = [h['metrics']['unrooted_rf_normalized'] - l['metrics']['unrooted_rf_normalized'] for l, h in pairs]
    roots = [int(h['metrics']['root_correct']) - int(l['metrics']['root_correct']) for l, h in pairs]
    objective = [h['objective'] - l['objective'] for l, h in pairs]
    work = [h['evaluations'] - l['evaluations'] for l, h in pairs]
    wall = [b[f]['wall_seconds'] - a[f]['wall_seconds'] for f in a]
    rss = [(b[f]['process_peak_rss_bytes'] - a[f]['process_peak_rss_bytes']) / 2**20 for f in a]
    bounds_rf, bounds_root = [], []
    for f in a:
        l, h = a[f].get('metrics'), b[f].get('metrics')
        lr = [l['unrooted_rf_normalized']] * 2 if l else [0., 1.]
        hr = [h['unrooted_rf_normalized']] * 2 if h else [0., 1.]
        lroot = [int(l['root_correct'])] * 2 if l else [0, 1]
        hroot = [int(h['root_correct'])] * 2 if h else [0, 1]
        bounds_rf.append([hr[0] - lr[1], hr[1] - lr[0]])
        bounds_root.append([hroot[0] - lroot[1], hroot[1] - lroot[0]])
    tolerance = 1e-10
    return dict(eligible=eligible, pairs=len(pairs),
                statuses_transition=dict(collections.Counter(a[f]['status'] + '->' + b[f]['status'] for f in a)),
                completion_gain=sum(completed(b[f]) and not completed(a[f]) for f in a),
                completion_loss=sum(completed(a[f]) and not completed(b[f]) for f in a),
                rf_delta=avg(rf), rf_delta_CI=interval(rf),
                rf_better=sum(x < -tolerance for x in rf), rf_tied=sum(abs(x) <= tolerance for x in rf),
                rf_worse=sum(x > tolerance for x in rf),
                root_delta=avg(roots), root_delta_CI=interval(roots),
                root_gained=sum(x == 1 for x in roots), root_lost=sum(x == -1 for x in roots),
                missing_RF_delta_range=[avg([v[i] for v in bounds_rf]) for i in (0, 1)],
                missing_root_delta_range=[avg([v[i] for v in bounds_root]) for i in (0, 1)],
                objective_delta_mean=avg(objective), objective_delta_median=median(objective),
                objective_increased=sum(x > 1e-7 for x in objective), objective_decreased=sum(x < -1e-7 for x in objective),
                objective_tied=sum(abs(x) <= 1e-7 for x in objective),
                paired_evaluation_delta_mean=avg(work), paired_evaluation_delta_median=median(work),
                additional_wall_seconds=sum(wall), wall_delta_mean=avg(wall), wall_delta_median=median(wall),
                wall_delta_CI=interval(wall), wall_geomean_ratio=math.exp(avg([math.log(b[f]['wall_seconds'] / a[f]['wall_seconds']) for f in a])),
                rss_delta_median_MiB=median(rss), rss_delta_mean_MiB=avg(rss),
                cases=[dict(family=l['family'], species=l['species'], regime=l['regime'],
                            rf_delta=h['metrics']['unrooted_rf_normalized'] - l['metrics']['unrooted_rf_normalized'],
                            root_delta=int(h['metrics']['root_correct']) - int(l['metrics']['root_correct']),
                            objective_delta=h['objective'] - l['objective'],
                            evaluations_low=l['evaluations'], evaluations_high=h['evaluations'],
                            wall_low=l['wall_seconds'], wall_high=h['wall_seconds'])
                       for l, h in pairs if l['metrics'] != h['metrics'] or same_model and h['objective'] < l['objective'] - 1e-7])


def table_number(x, digits=4):
    return '—' if x is None else f'{x:.{digits}f}'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--tables', type=Path, required=True)
    args = parser.parse_args()
    root = args.directory.resolve()
    rows, plan = read(root / 'results.json'), read(root / 'execution-plan.json')
    assert len(rows) == len(plan) == 1944
    assert {(r['family'], r['cap'], r['method']) for r in rows} == {(r['family'], r['cap'], r['method']) for r in plan}
    for r in rows:
        if r['metrics'] is not None:
            trace = [json.loads(line) for line in (Path(r['folder']) / 'result.search.jsonl').read_text().splitlines()]
            r['parameter_fit_trace_stages'] = sum(x['action'] in ('parameters', 'parameters-budget') for x in trace)
    aggregates, budget_effects, model_effects = [], [], []
    for species in [None, 8, 16, 32]:
        selection = [r for r in rows if species is None or r['species'] == species]
        for cap in CAPS:
            for method in METHODS:
                group = [r for r in selection if r['cap'] == cap and r['method'] == method]
                aggregates.append(dict(species=species, cap=cap, method=method, **aggregate(group)))
            for model in ['DL', 'DTL', 'DTLX']:
                for high, low in [('dated', 'undated'), ('scaled', 'undated'), ('dated', 'scaled')]:
                    effect = paired([r for r in selection if r['cap'] == cap and r['method'] == low + '_' + model],
                                    [r for r in selection if r['cap'] == cap and r['method'] == high + '_' + model], same_model=False)
                    # Objective units/model normalizations differ across these models.
                    for key in list(effect):
                        if key.startswith('objective_'):
                            del effect[key]
                    for case in effect['cases']:
                        del case['objective_delta']
                    model_effects.append(dict(species=species, cap=cap, high=high + '_' + model,
                                             low=low + '_' + model, **effect))
        for method in METHODS:
            for low, high in [(6000, 20000), (20000, 60000), (6000, 60000)]:
                budget_effects.append(dict(species=species, method=method, low=low, high=high,
                                           **paired([r for r in selection if r['method'] == method and r['cap'] == low],
                                                    [r for r in selection if r['method'] == method and r['cap'] == high])))
    by_regime = [dict(species=species, regime=regime, cap=cap, method=method,
                     **aggregate([r for r in rows if r['species'] == species and r['regime'] == regime and r['cap'] == cap and r['method'] == method]))
                 for species in [8, 16, 32] for regime in ['DL', 'DTL', 'DTLX', 'MSC'] for cap in CAPS for method in METHODS]
    baseline = [r for r in read(Path(read(root / 'protocol.json')['source']) / 'results.json') if r['condition'] == 'correct']
    old_lookup = {(r['family'], r['method']): r for r in baseline}
    historical = []
    for r in rows:
        if r['cap'] != 6000:
            continue
        old = old_lookup[r['family'], r['method']]
        fingerprint = lambda x: (x.get('metrics'), x.get('parameters'), x.get('eta'), x.get('evaluations'))
        historical.append(dict(family=r['family'], method=r['method'], old_status=old['status'], new_status=r['status'],
                               equal_returned_fingerprint=fingerprint(old) == fingerprint(r) if old['metrics'] is not None and r['metrics'] is not None else None))
    result = dict(suite=read(root / 'protocol.json')['suite'], runs=len(rows), independent_families=72,
                  statuses=dict(collections.Counter(r['status'] for r in rows)),
                  failure_messages=dict(collections.Counter(r.get('error', 'unknown') for r in rows if r['status'] == 'failed')),
                  aggregates=aggregates, budget_effects=budget_effects, model_effects=model_effects,
                  regime_summaries=by_regime, old_20s_40round_6000_comparison=historical,
                  additional_independent_families=0, analysis_sha256=sha(__file__),
                  total_wall_hours=sum(r['wall_seconds'] for r in rows) / 3600,
                  total_cpu_hours=sum(r.get('cpu_seconds', 0) for r in rows) / 3600,
                  measured_at_range=[min(r['started_at'] for r in rows), max(r['measured_at'] for r in rows)])
    dump(root / 'analysis.json', result)
    lines = ['# 正しい入力の評価上限比較・全表', '',
             '72独立ファミリー、追加独立ファミリー0。各capは同じ初期木から独立に再実行。',
             '300秒・200 roundsは全段階で共通。各入力1回測定、同じ消費時間・評価数ではない。',
             'RFは非根付き正規化RF。根は真の根の二分割一致。successは探索の通常停止で、大域最適性ではない。',
             'S/P/F/T/L/M = success/partial/failed/timeout/late/missing。時間/RSSは失敗を含む全試行の中央値。',
             '対応差は上段階−下段階。family bootstrap探索的95%区間、5000回、seed451、多重比較補正なし。',
             '欠損範囲は不明RF/根を[0,1]とした有限コホートの最良・最悪範囲であり信頼区間ではない。', '']
    for species in [None, 8, 16, 32]:
        lines += [f'## {"全72" if species is None else str(species) + "種"}ファミリーの集計', '',
                  '| 方法 | 上限 | S/P/F/T/L/M | 通常停止/予定 | 境界も停止/予定 | 出力 | RF ↓ | 根正解/出力 | wall s | peak MiB | eval中央値 | fit trial0 |',
                  '|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for r in aggregates:
            if r['species'] != species:
                continue
            lines.append(f"| {r['method']} | {r['cap']} | {'/'.join(str(r['statuses'][s]) for s in STATUSES)} | {r['completed']}/{r['eligible']} | {r['completed_including_DTLX_boundary']}/{r['eligible']} | {r['outputs']}/{r['eligible']} | {table_number(r['rf'])} | {r['root_correct']}/{r['outputs']} | {table_number(r['median_wall'], 3)} | {table_number(r['median_RSS_MiB'], 2)} | {table_number(r['evaluations_median'], 0)} | {r['fit_trials_zero']} |")
        lines += ['', '### 追加評価の対応差', '',
                  '| 方法 | 段階 | 対応/予定 | RF差 [95%区間] | RF改善/同/悪化 | 根差 [95%区間] | 根得/失 | 完了得/失 | 追加wall s | wall倍率 | RF欠損範囲 |',
                  '|---|---|---:|---|---|---|---|---|---:|---:|---|']
        for r in budget_effects:
            if r['species'] != species:
                continue
            ci = lambda v: '—' if v is None else '[' + ', '.join(table_number(x) for x in v) + ']'
            lines.append(f"| {r['method']} | {r['low']}→{r['high']} | {r['pairs']}/{r['eligible']} | {table_number(r['rf_delta'])} {ci(r['rf_delta_CI'])} | {r['rf_better']}/{r['rf_tied']}/{r['rf_worse']} | {table_number(r['root_delta'])} {ci(r['root_delta_CI'])} | {r['root_gained']}/{r['root_lost']} | {r['completion_gain']}/{r['completion_loss']} | {table_number(r['additional_wall_seconds'], 2)} | {table_number(r['wall_geomean_ratio'], 2)} | {ci(r['missing_RF_delta_range'])} |")
    args.tables.write_text('\n'.join(lines) + '\n')
    flat = [{k: v for k, v in r.items() if not isinstance(v, (dict, list))} for r in aggregates]
    with (root / 'summary.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(flat[0]))
        writer.writeheader()
        writer.writerows(flat)
    fields = ['family', 'species', 'regime', 'copies', 'cap', 'method', 'status', 'stop_reason',
              'reused', 'started_at', 'measured_at', 'evaluations', 'fit_trials', 'objective', 'eta',
              'wall_seconds', 'cpu_seconds', 'process_peak_rss_bytes', 'key', 'RF', 'root_correct']
    with (root / 'results.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for r in rows:
            metrics = r['metrics'] or {}
            writer.writerow(dict({k: r.get(k) for k in fields}, RF=metrics.get('unrooted_rf_normalized'), root_correct=metrics.get('root_correct')))
    print(json.dumps({k: result[k] for k in ['runs', 'statuses', 'total_wall_hours', 'total_cpu_hours', 'measured_at_range']}))


if __name__ == '__main__':
    main()
