"""Render the completed expanded comparison and its inspectable evidence."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from msc_comparison_expanded import BASE, ROOT, METHODS, frozen, dump

protocol = frozen()
report = json.loads((BASE / 'analysis.json').read_text())
verification = json.loads((BASE / 'verification.json').read_text())
search_audit = json.loads((ROOT / 'docs/validation/msc-expanded-search-audit.json').read_text())
assert verification['status'] == 'passed' and report['executions'] == protocol['executions']

labels = dict(sequence='Sequence', MSC_max='MSC max', MSC_sum='MSC sum',
              aioi_DTL='aioi DTL', aioi_DTLX='aioi DTLX', GeneRax_DTL='GeneRax DTL')
colors = ['#64748b', '#7c3aed', '#2563eb', '#ea580c', '#dc2626', '#059669']
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.spines.top': False,
                     'axes.spines.right': False, 'figure.facecolor': 'white', 'savefig.facecolor': 'white'})
figures = ROOT / 'docs/figures'
figures.mkdir(exist_ok=True)
fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4), sharey=True, layout='constrained')
for ax, n in zip(axes, [4, 8]):
    positions = np.arange(2)
    for i, method in enumerate(METHODS):
        values = [report['results'][f'{n}-species:n{sites}']['methods'][method]['RF'] for sites in [100, 500]]
        ax.bar(positions + (i - 2.5) * .12, values, width=.11, label=labels[method], color=colors[i])
    ax.set_xticks(positions, ['100 sites', '500 sites'])
    ax.set_title(f'{n} species / 60 independent genealogies')
    ax.grid(axis='y', alpha=.18)
    ax.set_axisbelow(True)
axes[0].set_ylabel('Mean normalized unrooted RF (lower is better)')
fig.legend(*axes[1].get_legend_handles_labels(), loc='outside lower center', ncols=6, frameon=False)
fig.suptitle('Fresh MSC-generated alignments: identical input trees and single-thread wall limits', fontsize=12)
fig.savefig(figures / 'msc-expanded-rf.png', dpi=180)
plt.close(fig)

comparators = ['sequence', 'aioi_DTL', 'aioi_DTLX', 'GeneRax_DTL']
fig, axes = plt.subplots(2, 2, figsize=(10.6, 6.3), sharex=True, layout='constrained')
for ax, key in zip(axes.flat, report['results']):
    for i, comparator in enumerate(comparators):
        pair = report['results'][key]['pairs']['MSC_sum-' + comparator]
        low, high = pair['CI95_pooled']
        ax.plot([low, high], [i, i], color='#2563eb', linewidth=2)
        ax.scatter([pair['delta']], [i], color='#2563eb', s=35, zorder=3)
    ax.axvline(0, color='#64748b', linestyle='--', linewidth=1)
    ax.set_yticks(range(len(comparators)), [labels[m] for m in comparators])
    ax.invert_yaxis()
    ax.grid(axis='x', alpha=.18)
    ax.set_title(key.replace('-species:n', ' species / ') + ' sites')
for ax in axes[1]:
    ax.set_xlabel('RF(MSC sum) − RF(comparator)')
fig.suptitle('Paired genealogy-bootstrap 95% intervals; pooled sensitivity across conditions', fontsize=12)
fig.savefig(figures / 'msc-expanded-pairs.png', dpi=180)
plt.close(fig)
dump(figures / 'msc-expanded-data.json', dict(source='benchmarks/results/msc-comparison-expanded/analysis.json',
    independent_families_per_size=60, chart_values=report['results']))

def number(x):
    return '—' if x is None else f'{x:.4f}'

lines = ['# MSC・DTL・DTLX・GeneRax の新規拡大比較', '',
    '2026-10-12。前回の小規模比較に続き、各条件の独立系譜を2個から10個へ増やした。',
    '凍結した実装で、新しい120独立系譜・480入力・6方式の計2,880実行を完了した。',
    'この評価は D/T/L のない MSC 生成条件に限定する。MSC方式だけが真の coalescent',
    '枝長を使うため、一般的な優劣や未知の人口動態での性能とは区別する。', '',
    '8種・100サイトではMSC sumと配列のみの差が−0.1000、pooled 95% CIは',
    '[−0.1633, −0.0383]。500サイトでも差は−0.0550 [−0.1017, −0.0150]だった。',
    '4種では配列のみへの改善を再現しなかった。8種・500サイトのDTLXとの差はCIがゼロを含み、',
    'すべての比較相手への優位は確定していない。max/sumの差も小さく、根の扱いの勝者は確定しない。', '',
    '## 条件と公平性', '',
    '- 4/8種、balanced/ladder、内部枝0.05/0.5/2 coalescent units、各セル10系譜。',
    '- 各サイズ60独立系譜。100/500サイト、NJ/random の2初期樹。実現した不一致による選別なし。',
    '- JC 配列モデル。population size=1、ploidy=1、recombination=0、真の系譜を0.1倍。',
    '- 6方式に同じ配列・mapping・初期樹・種樹を与え、1スレッド・外部時間上限15秒で直列実行。',
    '- MSCの枝長調整・候補選別、aioiの既存ML探索は変更せず、SPR半径5。',
    '- aioi/MSCは20万評価・100ラウンド。GeneRaxには同じ評価数上限を指定する機能がない。',
    '- DTL/DTLX/GeneRaxは種樹のトポロジーを使う。MSCだけが既知の coalescent 枝長を使う。',
    '- GeneRax 2.1.3 の同一commitをC/C++とも -O3、assertion有効、MPI/OpenMPなしで再ビルド。',
    '- 配列のみは根を推定しない。MSC sumの出力根は条件付き最大確率の根であり、目的関数は根の確率和。', '',
    'GeneRaxの固定種樹・DTLモデルは[公式説明](https://github.com/BenoitMorel/GeneRax/blob/56f3ed0fb55a6e57397d2816348b70e4c31a3890/README.md)、',
    'MSCの時間尺度は[msprime公式説明](https://tskit.dev/msprime/docs/stable/ancestry.html#sec-ancestry-ploidy)で確認した。',
    'GeneRaxは比較専用の独立プロセスであり、aioi製品へコードをリンク・同梱していない。', '',
    '## 精度', '',
    '正規化した非根付き RF（小さいほど良い）。各行は60系譜×2初期樹。', '',
    '| 条件 | 配列のみ | MSC max | MSC sum | aioi DTL | aioi DTLX | GeneRax DTL |',
    '|---|---:|---:|---:|---:|---:|---:|']
for key, entry in report['results'].items():
    lines.append('| ' + key + ' | ' + ' | '.join(number(entry['methods'][m]['RF']) for m in METHODS) + ' |')
lines += ['', '![平均樹形誤差](figures/msc-expanded-rf.png)', '', '## 系譜単位の差と不確実性', '',
    '初期樹を系譜内で平均し、サイト長ごとに60独立系譜を1万回 paired bootstrap した。',
    '初期樹やサイト長を独立標本として数えていない。層別CIは形状・内部枝の構成を固定し、',
    'pooled CIは条件混合も変動させる。双方を生成前に規定した。各比較のCIは多重比較補正なしで、',
    '平均値だけを根拠にすべての条件での優位を結論しない。負の差はMSC sumのRFが小さいことを示す。', '',
    '| 条件 | 比較相手 | sum−相手 | 層別95% CI | pooled 95% CI | 勝/同等/敗（系譜） |',
    '|---|---|---:|---|---|---|']
for key, entry in report['results'].items():
    for comparator in comparators:
        pair = entry['pairs']['MSC_sum-' + comparator]
        interval = lambda name: '[' + ', '.join(number(v) for v in pair[name]) + ']'
        lines.append(f'| {key} | {labels[comparator]} | {number(pair["delta"])} | {interval("CI95_stratified")} | {interval("CI95_pooled")} | {pair["wins"]}/{pair["ties"]}/{pair["losses"]} |')
lines += ['', '![対応する系譜での差](figures/msc-expanded-pairs.png)', '',
    '## 根の精度', '',
    '真の遺伝子樹の根分割に一致した数（各120実行）。配列のみの根は任意なので除外した。',
    '非根付き樹形の改善は、真の根を一様に復元できることを意味しない。', '',
    '| 条件 | MSC max | MSC sum | aioi DTL | aioi DTLX | GeneRax DTL |',
    '|---|---:|---:|---:|---:|---:|']
for key, entry in report['results'].items():
    lines.append('| ' + key + ' | ' + ' | '.join(str(entry['methods'][m]['root_correct']) + '/120' for m in METHODS[1:]) + ' |')
lines += ['', '## 実行状態・探索依存', '', f'全体の実行状態: `{report["statuses"]}`。',
    'partial は評価上限内の best-so-far を保持した実行。success も局所探索であり大域最適性を意味しない。',
    '時間上限・失敗・欠測は削除せず保存する。比較値は両方式で2初期樹がそろう系譜に対応させる。', '',
    '| 条件 | 方式 | success/partial/timeout/failed | 平均秒 | 最大RSS MB | 初期樹で異なる非根付き樹形/60 |',
    '|---|---|---|---:|---:|---:|']
for key, entry in report['results'].items():
    for method in METHODS:
        v = entry['methods'][method]
        counts = '/'.join(str(v['statuses'].get(s, 0)) for s in ['success', 'partial', 'timeout', 'failed'])
        lines.append(f'| {key} | {labels[method]} | {counts} | {v["mean_seconds"]:.3f} | {v["max_rss_bytes"]/1e6:.2f} | {v["initial_start_disagreeing_topologies"]} |')
lines += ['', '時間はプロセス起動・出力・最終診断を含む、このmacOS arm64ワークステーションでの観測値。',
    '実装・探索・境界条件の違いがあるため、同じ評価数や目的関数値を方式間で同一視しない。', '',
    '上限に達した17件を除く感度分析も保存した。8種の平均的な改善方向は保たれたが、',
    '難しい例を除外する選択になるため、全件を含めた主解析と区別する。',
    '[完了実行のみの感度分析](validation/msc-expanded-completed-sensitivity.json)', '',
    '## 正の転移パラメータ', '',
    '真の T=0 でも、DTLモデルがILS由来の不一致を正の転移propensityで吸収する場合がある。',
    '以下は「転移イベント検出率」ではなく、fitted dimensionless propensity の正値頻度である。',
    '閾値1e-6/0.001/0.01を事前規定し、境界近傍への依存を保存した。', '',
    '| 条件 | 方式 | T>1e-6 | T>0.001 | T>0.01 | 平均T |',
    '|---|---|---:|---:|---:|---:|']
for key, entry in report['results'].items():
    for method in ['aioi_DTL', 'aioi_DTLX', 'GeneRax_DTL']:
        v = entry['methods'][method]
        values = v['fitted_transfer_fraction']
        lines.append(f'| {key} | {labels[method]} | {values["1e-06"]:.3f} | {values["0.001"]:.3f} | {values["0.01"]:.3f} | {v["mean_fitted_transfer"]:.4f} |')
lines += ['', '## 探索とモデルの好みの診断', '',
    '960件のaioi DTL/DTLX fitそれぞれに、配列のみ・MSC sum・GeneRaxが返した樹を与え、',
    '元の最終固定パラメータで計2,880候補を評価した。パラメータ・根・枝長は再最適化しない。',
    '元のスコアより高い候補は5件の入力/モデル組に見つかった（success後3件、partial後2件）。',
    'いずれも非根付きRFは同じであり、検出したスコアの見逃しから樹形誤差の改善は確認できなかった。',
    '最大スコア差は約0.783。元のratesで確率ゼロになる候補もあり、候補の再推定なしに',
    'モデルの好みと探索不足を完全に切り分けたとは言えない。この検査は見逃しの下限診断である。',
    '[全診断記録](validation/msc-expanded-search-audit.json)', '',
    '## 独立検証と保存先', '',
    f'- 入力・ソース・実行ファイルの凍結hash確認。実行件数 **{verification["executions"]}**。',
    f'- DendroPyによる独立 rooted/unrooted RF照合 **{verification["independent_RF_checks"]}** 件。',
    f'- aioiの最終固定パラメータで再評価 **{verification["fixed_final_parameter_reevaluations"]}** 件。最大差 `{verification["maximum_fixed_score_error"]:.3g}`。',
    f'- GeneRax樹のJC配列尤度をaioiで独立計算 **{verification["GeneRax_JC_sequence_checks"]}** 件。丸め後statsとの最大差 `{verification["maximum_rounded_GeneRax_JC_difference"]:.3g}`。',
    f'- 真の系譜のMSC確率をdense CTMCで独立計算 **{verification["independent_dense_MSC_checks"]}** 件。最大log差 `{verification["maximum_dense_log_error"]:.3g}`。',
    '- 目的関数、探索履歴の単調性、評価数、根重み正規化、最終状態を確認。', '',
    '[protocol](validation/msc-expanded-protocol.json)、[集計](validation/msc-expanded-summary.json)、',
    '[独立検証](validation/msc-expanded-verification.json)、[比較依存物](validation/generax-expanded-dependency.json)。',
    '全入力・コマンド・出力・ログ・manifest は `benchmarks/results/msc-comparison-expanded/` に保持。', '',
    '## 再現と範囲', '', '```sh',
    'python benchmarks/generax/msc_comparison_expanded.py setup',
    'python benchmarks/generax/msc_comparison_expanded.py run',
    'python benchmarks/generax/msc_comparison_expanded.py analyze',
    'python benchmarks/generax/msc_comparison_expanded.py verify',
    'python benchmarks/generax/msc_expanded_search_audit.py',
    'python benchmarks/generax/msc_expanded_report.py', '```', '',
    'Python 3.12、msprime 1.4.4、NumPy 2.5.4、SciPy 1.18.1、DendroPy 5.0.8、jsonschema、',
    'Matplotlibを開発環境に使う。通常のC++製品ビルドはこれらを要求しない。',
    '`setup` は既存実験を拒否し、`run` は完了記録を読み戻す。新規評価は `--directory` に',
    '新しい保存先を指定する。既存の入力・protocol・hashを書き換えて再利用しない。', '',
    'この評価には D/T/L を含む生成条件、多コピー、未知の人口動態、gene timesと配列の',
    'joint integration、32/50種のMSC探索を含めない。一般DTL+MSCの実装・製品採用には',
    'これらの条件と、局所探索・モデルの好みを切り分ける追加検証が必要である。', '',
    '次の優先課題は、同じ候補樹の根・枝長・DTL/ηを再推定した診断と、coalescent枝長を',
    '未知にしたMSCの感度評価である。今回の8種での改善は単一コピーMSC研究を続ける根拠になるが、',
    '既知の真値に依存したまま多コピーDL+MSCや製品統合へ進む根拠にはしない。', '']
(ROOT / 'docs/msc_expanded_comparison.md').write_text('\n'.join(lines))
print('Wrote docs/msc_expanded_comparison.md and two PNG figures')
