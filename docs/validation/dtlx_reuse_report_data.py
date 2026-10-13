"""Derive repository report/figure from the frozen primary study, without tuning."""
import json,statistics
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[2]
base=ROOT/'benchmarks/results/dtlx-reuse-heldout-final'
a=json.loads((base/'analysis.json').read_text());v=json.loads((base/'verification.json').read_text());r=json.loads((base/'results.json').read_text())
for name in ['analysis','verification','protocol']:(ROOT/f'docs/validation/dtlx-reuse-heldout-{name}.json').write_text((base/f'{name}.json').read_text())
lines=['| 条件 | family / 入力 | η MAE 既存→再利用 | RF 既存→再利用 | 対応wall比median |','|---|---:|---:|---:|---:|']
for suite in ['pure-X1','DTLX','MSC','MLMSC-II']:
 x=a['results'][suite];u=x['methods']['DTLX'];w=x['methods']['reuse'];e=u['family_mean_eta_MAE'];err='—' if e is None else f"{e:.6f} → {w['family_mean_eta_MAE']:.6f}"
 families=len({t['family'] for t in r if t['suite']==suite});inputs=sum(t['method']=='DTLX' and t['suite']==suite for t in r)
 lines.append(f"| {suite} | {families} / {inputs} | {err} | {u['family_mean_RF']:.6f} → {w['family_mean_RF']:.6f} | {x['comparisons']['reuse']['median_paired_wall_ratio']:.3f} |")
s=a['state_equivalence'];t=a['timing'];whole=a['results']['all'];known=a['results']['X1-combined'];u=known['methods']['DTLX'];w=known['methods']['reuse']
lines+=['',f"全実行の終了状態は{a['statuses']}。欠落ペア{len(whole['comparisons']['reuse']['missing_pairs'])}。最大総評価回数は{max(x['total_counted_evaluations'] for x in r):,}、最大wall時間は{max(x['wall_seconds'] for x in r):.3f}秒。部分結果を主集計へ含めた。",'',f"既知η全体のfamily MAEは{u['family_mean_eta_MAE']:.9f}→{w['family_mean_eta_MAE']:.9f}、RMSEは{u['family_eta_RMSE']:.9f}→{w['family_eta_RMSE']:.9f}。全family RFは{whole['methods']['DTLX']['family_mean_RF']:.9f}→{whole['methods']['reuse']['family_mean_RF']:.9f}。",'',f"264対中、返却treeの文字列一致{s['identical_tree']}、model完全一致{s['identical_model']}、scores完全一致{s['identical_scores']}、総評価回数一致{s['identical_evaluations']}。最大η差{s['maximum_eta_difference']:.3g}、最大目的関数差{s['maximum_objective_difference']:.3g}。",'',f"対応wall比medianは{whole['comparisons']['reuse']['median_paired_wall_ratio']:.6f}。family幾何平均wall比{t['family_geometric_mean_wall_ratio']:.6f}、95%区間{t['CI95_family_geometric_wall_ratio']}。CPU比medianは{t['median_paired_cpu_ratio']:.6f}。wall総時間は{sum(x['wall_seconds'] for x in r if x['method']=='DTLX'):.3f}→{sum(x['wall_seconds'] for x in r if x['method']=='reuse'):.3f}秒。",'',f"独立検算は{v['dense_archived_raw_DTLX_replays']}件の旧版dense再評価（最大差{v['maximum_dense_score_error']:.3g}）、{v['independent_SciPy_sequence_checks']}件のSciPy配列尤度（{v['maximum_sequence_error']:.3g}）、{v['independent_DendroPy_RF_checks']}件のRF。schema、全総予算、traceの単調性、MSC/penalty off、入力・source・binary・libraryのhashを確認した。",'','速度比1未満は短縮を表す。有限の同じ評価上限で到達した解の精度比較であり、浮いた時間を追加評価へ再配分する探索変更は今回含めない。','', '![Precision and paired speed](figures/dtlx_reuse_comparison.png)']
p=ROOT/'docs/dtlx_computation_reuse.md';text=p.read_text();assert '<!-- RESULTS -->' in text;p.write_text(text.replace('<!-- RESULTS -->','\n'.join(lines)))
pairs={}
for x in r:pairs.setdefault(x['dataset'],{})[x['method']]=x
fig,axes=plt.subplots(1,3,figsize=(12,3.9),layout='constrained');colors=['#475569','#008c80']
for ax,metric,suites,title in [(axes[0],'family_mean_eta_MAE',['pure-X1','DTLX'],'Eta MAE (known X1 truth)'),(axes[1],'family_mean_RF',['pure-X1','DTLX','MSC','MLMSC-II'],'Unrooted RF')]:
 positions=np.arange(len(suites))
 for i,m in enumerate(['DTLX','reuse']):ax.bar(positions+(i-.5)*.34,[a['results'][s]['methods'][m][metric] for s in suites],width=.34,color=colors[i],label='Archived DTLX' if i==0 else 'Computation reuse')
 ax.set_xticks(positions,suites,rotation=15);ax.set_title(title);ax.set_ylim(0);ax.spines[['top','right']].set_visible(False);ax.set_ylabel('Family mean; lower is better')
axes[0].legend(frameon=False,fontsize=9)
suites=['pure-X1','DTLX','MSC','MLMSC-II'];ratios=[]
for suite in suites:ratios.append([p['reuse']['wall_seconds']/p['DTLX']['wall_seconds'] for p in pairs.values() if p['DTLX']['suite']==suite])
axes[2].boxplot(ratios,tick_labels=suites,showfliers=False);axes[2].axhline(1,color='#94a3b8',linestyle='--');axes[2].set_ylabel('Paired end-to-end wall ratio');axes[2].set_title('Speed (ratio < 1 is faster)');axes[2].tick_params(axis='x',labelrotation=15);axes[2].spines[['top','right']].set_visible(False)
fig.suptitle('Same 200,000 total evaluations / 60 s / 1 CPU thread; all partials retained',fontsize=11)
for ext in ['png','svg']:fig.savefig(ROOT/f'docs/figures/dtlx_reuse_comparison.{ext}',dpi=180)
print(json.dumps(dict(status='derived',precision=s,timing=t),indent=2))

svg=ROOT/"docs/figures/dtlx_reuse_comparison.svg"
svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines())+"\n")
