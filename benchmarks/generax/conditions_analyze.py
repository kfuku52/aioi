"""Exploratory family-paired stress analysis with explicit incomplete denominators."""
import argparse,csv,json,math,statistics
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np


def interval(values):
    if not values:return None
    x=np.asarray(values,dtype=float);rng=np.random.default_rng(20261023)
    samples=np.mean(x[rng.integers(len(x),size=(10000,len(x)))],axis=1)
    return dict(n=len(x),mean=float(x.mean()),ci95=np.quantile(samples,[.025,.975]).tolist())


def main():
    p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True)
    p.add_argument('--report',type=Path,default=Path('docs/accuracy_generax_expanded.md'));o=p.parse_args();base=o.directory
    rows=json.loads((base/'results.json').read_text());data=json.loads((base/'datasets.json').read_text())
    assert len(rows)==sum(len(d['methods'])*d['repetitions'] for d in data),'Incomplete benchmark inventory'
    unique={};timing={};process_time={}
    for d in data:
        for method in d['methods']:
            selected=[r for r in rows if r['dataset']==d['id'] and r['method']==method]
            assert len(selected)==d['repetitions']
            unique[d['id'],method]=selected[0]
            if all(r['status']=='success' for r in selected):
                assert all(r['metrics']==selected[0]['metrics'] for r in selected),'Accuracy nondeterminism'
                timing[d['id'],method]=statistics.median(r['wall_seconds'] for r in selected)
                # Keep both parent perf-counter elapsed and time(1) child elapsed, whose printed resolution is 0.01 s.
                import re
                times=[]
                for r in selected:
                    match=re.search(r'([0-9.]+)\s+real\s+([0-9.]+)\s+user\s+([0-9.]+)\s+sys',
                                    (Path(r['output_directory'])/'stderr.log').read_text())
                    if match:times.append(float(match[1]))
                if len(times)==len(selected):process_time[d['id'],method]=statistics.median(times)
    def pair(selected,a='aioi',b='GeneRax'):
        complete=[d for d in selected if all(unique[d['id'],m]['status']=='success' and (d['id'],m) in timing for m in [a,b])]
        emitted=[d for d in selected if all('metrics' in unique[d['id'],m] for m in [a,b])]
        def cluster_diffs(inputs):
            by_family=defaultdict(list)
            for d in inputs:by_family[d['family']].append(unique[d['id'],a]['metrics']['unrooted_rf_normalized']-unique[d['id'],b]['metrics']['unrooted_rf_normalized'])
            return [statistics.mean(v) for v in by_family.values()]
        rf_diffs=cluster_diffs(complete);logs=defaultdict(list);child_logs=defaultdict(list)
        for d in complete:
            logs[d['family']].append(math.log(timing[d['id'],a]/timing[d['id'],b]))
            if all(process_time.get((d['id'],m),0)>0 for m in [a,b]):
                child_logs[d['family']].append(math.log(process_time[d['id'],a]/process_time[d['id'],b]))
        speed=interval([statistics.mean(v) for v in logs.values()]);child_speed=interval([statistics.mean(v) for v in child_logs.values()])
        means={m:statistics.mean(unique[d['id'],m]['metrics']['unrooted_rf_normalized'] for d in complete) if complete else None for m in [a,b]}
        emitted_means={m:statistics.mean(unique[d['id'],m]['metrics']['unrooted_rf_normalized'] for d in emitted) if emitted else None for m in [a,b]}
        other_metrics={m:{key:statistics.mean(unique[d['id'],m]['metrics'][key] for d in complete) if complete else None
                             for key in ['rooted_rf_normalized','quartet_error','root_correct','topology_exact','rooted_tree_exact']} for m in [a,b]}
        statuses={m:dict(Counter(unique[d['id'],m]['status'] for d in selected)) for m in [a,b]}
        diffs=[unique[d['id'],a]['metrics']['unrooted_rf_normalized']-unique[d['id'],b]['metrics']['unrooted_rf_normalized'] for d in complete]
        return dict(a=a,b=b,inputs=len(selected),independent_families=len({d['family'] for d in selected}),complete_pairs=len(complete),emitted_pairs=len(emitted),
                    status_counts=statuses,RF_mean=means,RF_difference=interval(rf_diffs),emitted_RF_mean=emitted_means,emitted_RF_difference=interval(cluster_diffs(emitted)),
                    wins_ties_losses=[sum(x<0 for x in diffs),sum(x==0 for x in diffs),sum(x>0 for x in diffs)],secondary_metrics=other_metrics,
                    wall_ratio=None if speed is None else math.exp(speed['mean']),wall_ratio_ci95=None if speed is None else [math.exp(x) for x in speed['ci95']],
                    time1_wall_ratio=None if child_speed is None else math.exp(child_speed['mean']),
                    median_wall={m:statistics.median(timing[d['id'],m] for d in complete) if complete else None for m in [a,b]},
                    median_RSS={m:statistics.median(unique[d['id'],m]['peak_rss_bytes'] for d in complete if unique[d['id'],m]['peak_rss_bytes'] is not None) if complete else None for m in [a,b]},
                    initial_RF=statistics.mean(d['initial_metrics']['unrooted_rf_normalized'] for d in selected))
    groups=[]
    for condition in sorted({d['condition'] for d in data}):
        selected=[d for d in data if d['condition']==condition];groups.append(dict(condition=condition,**pair(selected)))
    stratified=[]
    for condition,regime in sorted({(d['condition'],d['regime']) for d in data}):
        stratified.append(dict(condition=condition,regime=regime,**pair([d for d in data if d['condition']==condition and d['regime']==regime])))
    baseline=[d for d in data if d['suite']=='information' and d['scale']==.3 and d['sites']==250]
    ablations=[dict(start=start,**pair([d for d in baseline if d['start']==start],a=a,b='aioi')) for start in ['NJ','random'] for a in ['aioi_no_seed','aioi_X']]
    starts=[]
    for method in ['aioi','GeneRax','aioi_no_seed','aioi_X']:
        values=[];counts=Counter()
        for d in baseline:
            if d['start']!='NJ':continue
            random_d=next(x for x in baseline if x['family']==d['family'] and x['start']=='random')
            n=unique[d['id'],method];r=unique[random_d['id'],method];counts.update([r['status']])
            if n['status']=='success' and r['status']=='success':values.append(r['metrics']['unrooted_rf_normalized']-n['metrics']['unrooted_rf_normalized'])
        starts.append(dict(method=method,random_minus_NJ=interval(values),random_status=dict(counts)))
    sampling=pair([d for d in data if d['suite']=='sampling'],'aioi_rho','aioi')
    main_aioi=[r for r in unique.values() if r['method']=='aioi' and 'estimated_model' in r]
    parameter_summary={}
    for suite in sorted({d['suite'] for d in data}):
        chosen=[r for r in main_aioi if r['suite']==suite]
        dtl=[r for r in chosen if r['regime']=='DTL'];dna=[r for r in chosen if r['model'].startswith('GTR')]
        parameter_summary[suite]=dict(emitted=len(chosen),DTL_inputs=len(dtl),DTL_transfer_zero=sum(r['estimated_model']['dtl_parameters']['transfer']==0 for r in dtl),
            rate_lower_bound_count=sum(any(x['at_lower_bound'] for x in r['parameter_diagnostics']['conditional_slices']) for r in chosen),
            DNA_boundary_count=sum(bool(r['parameter_diagnostics']['DNA_boundary_axes']) for r in chosen),
            gamma_estimates=[r['estimated_model']['gamma_shape'] for r in chosen if '+G' in r['model']],
            GTR_frequency_RMSE=[float(np.sqrt(np.mean((np.array(r['estimated_model']['frequencies'])-np.array([.4,.1,.2,.3]))**2))) for r in dna])
    cross=json.loads((base/'cross-scores.json').read_text());better=[x for x in cross if x['source']=='GeneRax' and x['feasible'] and x['other_minus_own']>1e-6]
    losses=[]
    for d in data:
        a,b=unique[d['id'],'aioi'],unique[d['id'],'GeneRax']
        if 'metrics' in a and 'metrics' in b and a['metrics']['unrooted_rf_normalized']>b['metrics']['unrooted_rf_normalized']:
            c=next((x for x in cross if x['dataset']==d['id'] and x['source']=='GeneRax'),None)
            losses.append(dict(dataset=d['id'],suite=d['suite'],aioi_RF=a['metrics']['unrooted_rf_normalized'],generax_RF=b['metrics']['unrooted_rf_normalized'],
                               statuses=[a['status'],b['status']],GeneRax_same_phi_minus_own=c['other_minus_own'] if c else None,external_feasible=c['feasible'] if c else None))
    summary=dict(families=len({d['family'] for d in data}),inputs=len(data),runs=len(rows),status_counts=dict(Counter(r['status'] for r in rows)),
                 unique_status_counts=dict(Counter(r['status'] for r in unique.values())),groups=groups,by_regime=stratified,ablations=ablations,starts=starts,
                 sampling_extra_information=sampling,parameters=parameter_summary,search_misses=better,accuracy_losses=losses,
                 incomplete=[{k:r.get(k) for k in ['dataset','method','repetition','status','wall_seconds','search','metrics']} for r in rows if r['status']!='success'],
                 no_single_overall_superiority_claim='heterogeneous stress suites, censored size results and small strata; not pooled to select a favorable aggregate')
    (base/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    fields=['dataset','family','suite','condition','regime','model','scale','sites','species','genes','start','method','repetition','status','wall_seconds','peak_rss_bytes',
            'unrooted_rf_normalized','rooted_rf_normalized','quartet_error','quartet_mode','root_correct','topology_exact','rooted_tree_exact']
    with (base/'accuracy.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for r in rows:writer.writerow({k:r.get('metrics',{}).get(k,r.get(k)) for k in fields})
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,3,figsize=(13,8),constrained_layout=True)
    info=[g for g in groups if g['condition'].startswith('information:') and g['condition'].endswith(':NJ')]
    for ax,scale in zip(axes[0],[.05,.3,1.2]):
        chosen=sorted([g for g in info if float(g['condition'].split(':')[1])==scale],key=lambda g:int(g['condition'].split(':')[2]))
        for method,color,label in [('aioi','#117f91','aioi'),('GeneRax','#d48035','GeneRax')]:
            ax.plot([int(g['condition'].split(':')[2]) for g in chosen],[g['RF_mean'][method] for g in chosen],'-o',color=color,label=label)
        ax.set_xscale('log');ax.set_xticks([50,250,2000],['50','250','2000']);ax.set_title(f'JC, scale {scale} (24 families)');ax.set_ylabel('Mean normalized RF');ax.set_xlabel('Sites');ax.grid(alpha=.2)
        for g in chosen:
            if g['complete_pairs']!=g['inputs']:
                ax.annotate(f'{g["complete_pairs"]}/{g["inputs"]} completed',xy=(int(g['condition'].split(':')[2]),g['RF_mean']['aioi']),xytext=(6,-20),textcoords='offset points',fontsize=8)
    axes[0,0].legend()
    for ax,suite in zip(axes[1],['event-rates','substitution','size']):
        chosen=[g for g in groups if g['condition'].startswith(suite+':')];pos=np.arange(len(chosen))
        for method,color,offset in [('aioi','#117f91',-.18),('GeneRax','#d48035',.18)]:
            values=[g['RF_mean'][method] if g['RF_mean'][method] is not None else np.nan for g in chosen]
            ax.bar(pos+offset,values,width=.35,color=color,label=method)
        labels=[g['condition'].split(':')[1] for g in chosen]
        if suite=='event-rates':
            labels=[{'high-duplication':'dup high','high-loss':'loss high','high-transfer':'transfer high','high-turnover':'turnover high','low-loss':'loss low','low-transfer':'transfer low'}[label] for label in labels]
        if suite=='size':labels=[f'{label}\n{g["complete_pairs"]}/{g["inputs"]} pairs' for label,g in zip(labels,chosen)]
        ax.set_xticks(pos,labels,rotation=30 if suite=='event-rates' else 0,ha='right' if suite=='event-rates' else 'center',fontsize=8)
        ax.set_title(suite+' (paired completed runs)');ax.set_ylabel('Mean normalized RF');ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
        ax.set_xlim(-.6,len(chosen)-.4)
        for i,g in enumerate(chosen):
            if not g['complete_pairs']:ax.text(i,.02,'No completed pairs',rotation=90,ha='center',fontsize=8)
    fig.suptitle('Frozen aioi vs GeneRax: broader conditions, 122 independent histories\nSmall strata are exploratory; size completion denominators shown',fontsize=12)
    fig.savefig(base/'conditions.png',dpi=170);fig.savefig(base/'conditions.svg');plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(11,4.5),constrained_layout=True)
    for method,color,marker in [('aioi','#117f91','o'),('GeneRax','#d48035','s')]:
        chosen=[r for r in unique.values() if r['method']==method]
        complete=[r for r in chosen if r['status']=='success'];timeouts=[r for r in chosen if r['status']=='timeout']
        axes[0].scatter([r['genes'] for r in complete],[timing[r['dataset'],method] for r in complete],s=20,alpha=.45,color=color,marker=marker,label=method)
        if timeouts:axes[0].scatter([r['genes'] for r in timeouts],[60]*len(timeouts),s=60,color=color,marker='^',label=method+' timeout (right censored)')
        memory=[r for r in chosen if r['peak_rss_bytes'] is not None]
        axes[1].scatter([r['genes'] for r in memory],[r['peak_rss_bytes']/1024**2 for r in memory],s=20,alpha=.45,color=color,marker=marker,label=method)
    axes[0].set_yscale('log');axes[0].axhline(60,color='#666',linestyle='--',linewidth=1);axes[0].set_ylabel('Whole-command wall seconds');axes[0].set_title('Primary methods: time and incomplete runs')
    axes[1].set_ylabel('Maximum RSS (MiB), time -l');axes[1].set_title('Reported peak process memory; timeout RSS unavailable')
    for ax in axes:ax.set_xlabel('Observed gene copies');ax.grid(alpha=.2);ax.legend(fontsize=8)
    fig.suptitle('Different sites/models/species are mixed here; these are workload plots, not a scaling law',fontsize=10)
    fig.savefig(base/'workloads.png',dpi=170);fig.savefig(base/'workloads.svg');plt.close(fig)
    def fmt(x):return '—' if x is None else f'{x:.4f}'
    lines=['# aioi / GeneRax 条件を広げた比較','',
           f'測定日2026-10-11、Apple M2 Max / macOS arm64。実装を前回のバイナリのまま固定し、新規 **{summary["families"]}履歴・{len(data)}入力・{len(rows)}実行**を評価した。状態内訳: `{summary["status_counts"]}`。条件別の結果から一律の優位性は主張しない。','',
           'RFは正規化した根なしRobinson–Foulds距離で、低いほど真の樹に近い。ΔRFはaioi−GeneRax、時間比はaioi/GeneRax。RF平均・時間比は両者が完了したペアのみ。部分結果・タイムアウトを分母と状態欄で明示し、タイムアウトを速度優位には数えない。','',
           '| 条件 | 完了ペア/入力 | aioi RF | GeneRax RF | ΔRF [探索的95%区間] | 時間比 | 勝/同/負 |','|---|---:|---:|---:|---:|---:|---:|']
    for g in groups:
        delta=g['RF_difference'];ci='—' if delta is None else f'{delta["mean"]:+.4f} [{delta["ci95"][0]:+.4f}, {delta["ci95"][1]:+.4f}]'
        lines.append(f'| {g["condition"]} | {g["complete_pairs"]}/{g["inputs"]} | {fmt(g["RF_mean"]["aioi"])} | {fmt(g["RF_mean"]["GeneRax"])} | {ci} | {fmt(g["wall_ratio"])} | '+ '/'.join(map(str,g['wins_ties_losses']))+' |')
    lines+=['','探索上限の部分結果も得られた精度として別途示す。以下は両者が樹を出力した全ペアで、収束完了を意味しない。タイムアウトで出力がないケースにはRFを補完しない。','',
            '| 未完了を含む条件 | 状態 aioi / GeneRax | 出力ペア/入力 | aioi RF | GeneRax RF |','|---|---|---:|---:|---:|']
    for g in groups:
        if g['complete_pairs']!=g['inputs']:
            lines.append(f'| {g["condition"]} | {g["status_counts"]["aioi"]} / {g["status_counts"]["GeneRax"]} | {g["emitted_pairs"]}/{g["inputs"]} | {fmt(g["emitted_RF_mean"]["aioi"])} | {fmt(g["emitted_RF_mean"]["GeneRax"])} |')
    lines+=['','時間比の主値は起動・出力を含む親プロセスの経過時間。通常は1回、標準条件（8種、JC、scale .3、250サイト、NJ）24入力のみ4回の中央値。4方法の実行順を巡回し、標準条件では各方法が各位置に1回ずつ入る。短い処理ではプロセス待機の粒度・起動負荷の影響が大きく、`time(1)`の子プロセス経過時間（表示精度0.01秒）による別の比もsummary.jsonに保存した。単回測定の時間差を安定した速度優位とは扱わない。','',
            '各RF区間は10,000回の対応付きファミリーブートストラップ（seed 20261023）。DL/DTLを分けた結果はsummary.jsonのby_regimeにある。同じ履歴の配列prefix・scale・初期樹・測定反復は独立標本に数えない。集計表の各層4–24履歴、regime別では2–12履歴と小さく、多重比較調整をしていない。','',
            '根と全樹の正確さ（完了ペアのみ。根はroot二分割の一致であり、樹形誤差の影響も含む）：','',
            '| 条件 | aioi 根一致 / 完全な根付き樹 | GeneRax 根一致 / 完全な根付き樹 |','|---|---:|---:|']
    for g in groups:
        a=g['secondary_metrics']['aioi'];b=g['secondary_metrics']['GeneRax']
        if g['complete_pairs']:
            lines.append(f'| {g["condition"]} | {a["root_correct"]:.1%} / {a["rooted_tree_exact"]:.1%} | {b["root_correct"]:.1%} / {b["rooted_tree_exact"]:.1%} |')
    lines+=['','初期樹・内部startの診断：','', '| 方法 | random−NJ ΔRF [95%区間] | random状態 |','|---|---:|---|']
    for x in starts:
        v=x['random_minus_NJ'];lines.append(f'| {x["method"]} | {v["mean"]:+.4f} [{v["ci95"][0]:+.4f}, {v["ci95"][1]:+.4f}] | {x["random_status"]} |' if v else f'| {x["method"]} | — | {x["random_status"]} |')
    lines+=['','| 追加方法−aioi | 初期樹 | ΔRF [95%区間] | 時間比 |','|---|---|---:|---:|']
    for x in ablations:
        v=x['RF_difference'];ci='—' if v is None else f'{v["mean"]:+.4f} [{v["ci95"][0]:+.4f}, {v["ci95"][1]:+.4f}]'
        lines.append(f'| {x["a"]} | {x["start"]} | {ci} | {fmt(x["wall_ratio"])} |')
    lines+=['','aioi_no_seedは同じバイナリの`--sequence-seed off`。aioi_XはDTLXでetaをML推定。真のX1/ILSを生成していないので、ここでのetaはモデル不一致・有限データへの反応として読む。これらの結果から方法を入力ごとに選び直して主比較の勝率を上げていない。','',
            '不完全検出はrho=.6で現存コピーを独立に間引く。主比較の両ツールはrhoを知らず完全検出を仮定する。aioi_rhoは既知rhoを与えた追加診断で、情報条件が異なるためGeneRaxへの優位性に含めない。',
            f'既知rho−aioiのΔRF: `{sampling["RF_difference"]}`、完了ペア {sampling["complete_pairs"]}/{sampling["inputs"]}。','',
            '探索・数値検証：','',
            f'- 同一aioi最終パラメータでGeneRaxの出力樹を固定採点すると、より高い目的関数の候補が **{len(better)}** 入力で残る。枝長・根・パラメータを再最適化していないため、候補が劣ることは探索最適性の証明にならない。高い目的関数が真の樹への近さを保証するわけでもない。',
            f'- aioiのRFが悪い入力は **{len(losses)}**。個別RF、同一パラメータ採点、完了状態はsummary.jsonのaccuracy_lossesに保存。',
            '- 全出力のRFをDendroPyで独立照合し、aioiの最終スコアは全最終パラメータを固定して再評価。DNA配列尤度はSciPyの行列指数・Gamma関数を使った独立pruningでも検証する。結果と許容差はverification.json。',
            '- 種数・コピー数の増加、評価回数、メモリー、rate境界、Gamma推定値、GTR頻度RMSEは生データ/summary.jsonに保存。条件付きスライスは他パラメータ固定であり、プロファイル尤度やパラメータ信頼区間ではない。','',
            '公平性と適用範囲：','',
            '- 同じ入力・開始樹・1 effective CPU worker・SPR半径5・同一60秒上限。aioiは500,000評価/100 joint rounds per startを設定。候補数・停止条件・パラメータ境界・置換モデル初期化は実装ごとに異なり、同じ計算量ではない。OS負荷とcore配置は未制御。',
            '- GeneRax 2.1.3の変更していないDebug設定は上流指定の-O3とassert有効。MPI無効。aioiは前回のReleaseバイナリ。原版・ソース・バイナリSHAは検証する。',
            '- GeneRaxのPARENTSは子孫への移動を許し、aioiは祖先・子孫双方を除外する。DTLの確率モデルが一致せず、raw joint LL同士を比較しない。DLにはこの移動制約の差がない。',
            '- AsymmeTree 2.3.2の連続時間D/L/T・非置換型転送から生成し、undatedモデルで推定。生成時のtime ratesと推定された無次元propensitiesを同じ値とみなしてrate誤差を計算しない。',
            '- binary、可視D≥1、DTLでは可視H≥1、所定gene-count範囲で選択。低転送・欠損・大規模条件もこの選択の影響を受ける。棄却252履歴を含む全生成過程を記録。',
            '- GTRはfreq(.4,.1,.2,.3)、exchange(1,4,1,1,3,1)。シミュレーター専用GTR constructorの不整合を避け、変更しないCUSTOM/PAML parserを使用しQを保存。両ツールは自由頻度・交換率をML推定（GeneRaxは+FOを明示）。Gammaは連続形状.4で生成し、双方G4 conditional meansで近似。',
            '- 50種80–120コピーは小標本の制限付きstress試験。1000種/10000コピー、AA/codon、真のILS/X1、dated推定、実データ、他CPU/OS、イベント再構成の精度は対象外。','',
            f'証拠: [事前プロトコル](../{base}/evaluation-protocol.json)、[生成履歴](../{base}/protocol.json)、[全実行](../{base}/results.json)、[CSV](../{base}/accuracy.csv)、[集計](../{base}/summary.json)、[独立検証](../{base}/verification.json)、[図](../{base}/conditions.png)。再現手順は[benchmark README](../benchmarks/generax/README.md)。','']
    o.report.write_text('\n'.join(lines))
    from conditions_findings import augment
    augment(base,o.report,summary,rows,data)
    print(json.dumps(dict(runs=len(rows),statuses=summary['status_counts'],search_misses=len(better),accuracy_losses=len(losses)),indent=2))

if __name__=='__main__':main()
