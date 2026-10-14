"""Generate source-bound overview tables; interpretation is maintained in the report."""
import argparse
from pathlib import Path

from dated_budget_ladder import read
from dated_budget_analyze import STATUSES, table_number as f


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    s = read(a.directory / 'analysis.json')
    lines = ['# 評価上限比較・主要数値', '',
             '72ファミリーは等重み。8/16/32種は32/32/8ファミリーで、種数は均等重みではない。',
             'RF・根精度は返った検証済み出力（success+partial）を分母とする。通常停止率は予定72を分母とする。',
             'wall/RSSは失敗・タイムアウトを含む全試行中央値。status S/P/F/T/L/Mを省略しない。', '',
             '| 方法 | cap | S/P/F/T/L/M | 通常停止/72 | 出力/72 | RF ↓ | 根正解/出力 | wall中央値 s | RSS中央値 MiB | 最大RSS MiB | 合計wall min |',
             '|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for method in [v + '_' + m for v in ['dated', 'undated', 'scaled'] for m in ['DL', 'DTL', 'DTLX']]:
        for cap in [6000, 20000, 60000]:
            r = next(r for r in s['aggregates'] if r['species'] is None and r['method'] == method and r['cap'] == cap)
            lines.append(f"| {method} | {cap} | {'/'.join(str(r['statuses'][x]) for x in STATUSES)} | {r['completed']}/72 | {r['outputs']}/72 | {f(r['rf'])} | {r['root_correct']}/{r['outputs']} | {f(r['median_wall'], 3)} | {f(r['median_RSS_MiB'], 2)} | {f(r['max_RSS_MiB'], 2)} | {f(r['total_wall_seconds']/60, 2)} |")
    lines += ['', '## 追加計算の効果（全72ファミリー）', '',
              '対応差は上限の大きい実行−小さい実行。追加wallは両段階の全試行合計差で、optimizerの継続時間ではない。',
              'RF/根/尤度差は双方に出力があるfamilyだけ。未出力を含めた範囲と種数別は全表を参照。', '',
              '| 方法 | 段階 | 対応/72 | RF差 | RF改善/同/悪化 | 根得/失 | 通常停止得/失 | 尤度改善/同/悪化 | 追加wall min |',
              '|---|---|---:|---:|---|---|---|---|---:|']
    for method in [v + '_' + m for v in ['dated', 'undated', 'scaled'] for m in ['DL', 'DTL', 'DTLX']]:
        for low, high in [(6000, 20000), (20000, 60000)]:
            r = next(r for r in s['budget_effects'] if r['species'] is None and r['method'] == method and r['low'] == low and r['high'] == high)
            lines.append(f"| {method} | {low}→{high} | {r['pairs']}/72 | {f(r['rf_delta'])} | {r['rf_better']}/{r['rf_tied']}/{r['rf_worse']} | {r['root_gained']}/{r['root_lost']} | {r['completion_gain']}/{r['completion_loss']} | {r['objective_increased']}/{r['objective_tied']}/{r['objective_decreased']} | {f(r['additional_wall_seconds']/60, 2)} |")
    lines += ['', '## 6万評価でのモデル差', '',
              '差は左−右。RFは負が左の改善、根精度は正が左の改善。区間は探索的95% family bootstrap。', '',
              '| 種 | 左/右 | 対応/予定 | RF差 [区間] | RF改善/同/悪化 | 根差 [区間] | 根得/失 |',
              '|---|---|---:|---|---|---|---|']
    ci = lambda x: '—' if x is None else '[' + ', '.join(f(v) for v in x) + ']'
    for r in s['model_effects']:
        if r['cap'] != 60000 or r['high'].startswith('dated') and r['low'].startswith('scaled'):
            continue
        lines.append(f"| {r['species'] or '全72'} | {r['high']}/{r['low']} | {r['pairs']}/{r['eligible']} | {f(r['rf_delta'])} {ci(r['rf_delta_CI'])} | {r['rf_better']}/{r['rf_tied']}/{r['rf_worse']} | {f(r['root_delta'])} {ci(r['root_delta_CI'])} | {r['root_gained']}/{r['root_lost']} |")
    a.output.write_text('\n'.join(lines) + '\n')
    print(a.output)


if __name__ == '__main__':
    main()
