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
    p.add_argument('--report',type=Path,default=Path('docs/accuracy_generax_optimized.md'));o=p.parse_args();base=o.directory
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
        selected=[d for d in data if d['condition']==condition];groups.append(dict(condition=condition,before=pair(selected,'aioi','aioi_before'),**pair(selected)))
    stratified=[]
    for condition,regime in sorted({(d['condition'],d['regime']) for d in data}):
        stratified.append(dict(condition=condition,regime=regime,**pair([d for d in data if d['condition']==condition and d['regime']==regime])))
    baseline=[d for d in data if d['suite']=='information' and d['scale']==.3 and d['sites']==250]
    ablations=[dict(start=start,**pair([d for d in baseline if d['start']==start],a=a,b='aioi')) for start in ['NJ','random'] for a in ['aioi_no_seed','aioi_X']]
    starts=[]
    for method in ['aioi','aioi_before','GeneRax','aioi_no_seed','aioi_X']:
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
    groups=summary['groups'];fig,axes=plt.subplots(1,2,figsize=(13,7),constrained_layout=True)
    labels=[g['condition'].replace('information:','seq:').replace('event-rates:','events:').replace('substitution:','model:') for g in groups]
    y=np.arange(len(groups));width=.23
    for offset,method,color in [(-width,'aioi_before','#999999'),(0,'aioi','#0072B2'),(width,'GeneRax','#D55E00')]:
        values=[]
        for g in groups:
            means=g['before']['RF_mean'] if method=='aioi_before' else g['RF_mean']
            values.append(means[method] if means[method] is not None else np.nan)
        axes[0].barh(y+offset,values,width,label=method,color=color)
    axes[0].set_yticks(y,labels,fontsize=8);axes[0].set_xlabel('Normalized RF: completed pairs (lower is better)');axes[0].legend()
    for method,key,color in [('GeneRax',None,'#D55E00'),('aioi_before','before','#999999')]:
        ratios=[(g if key is None else g[key])['wall_ratio'] for g in groups]
        axes[1].plot(ratios,y,'o',label='aioi / '+method,color=color)
    axes[1].axvline(1,color='black',linewidth=.8);axes[1].set_xscale('log');axes[1].set_yticks(y,labels,fontsize=8);axes[1].set_xlabel('Paired geometric wall ratio: completed pairs');axes[1].legend()
    for ax in axes:ax.invert_yaxis();ax.grid(axis='x',alpha=.2)
    for extension in ['png','svg']:fig.savefig(base/('comparison.'+extension),dpi=170)
    lines=['# aioi 最適化後の比較','',f"{summary['families']} independent histories, {summary['inputs']} inputs, {summary['runs']} serial commands.",'',
        '各条件を独立に評価する。精度は反復数を増やしても独立標本を増やさず、family単位で対応付きbootstrapを行う。区間は探索的95%区間で多重比較補正はしない。時間比は両者が完走した入力の幾何平均。打切りや部分結果を成功として混ぜない。','',
        '| 条件 | 完走 aioi / 旧版 / GeneRax | RF aioi / 旧版 / GeneRax | 時間比 aioi / 旧版 | 時間比 aioi / GeneRax |',
        '|---|---|---|---|---|']
    def fmt(x):return '—' if x is None else f'{x:.4f}'
    for g in groups:
        old=g['before'];n=g['inputs'];counts=[g['status_counts']['aioi'].get('success',0),old['status_counts']['aioi_before'].get('success',0),g['status_counts']['GeneRax'].get('success',0)]
        means=[g['RF_mean']['aioi'],old['RF_mean']['aioi_before'],g['RF_mean']['GeneRax']]
        lines.append('| '+g['condition']+' | '+' / '.join(str(x)+'/'+str(n) for x in counts)+' | '+' / '.join(fmt(x) for x in means)+' | '+fmt(old['wall_ratio'])+' | '+fmt(g['wall_ratio'])+' |')
    lines+=['','RFの3列は、旧版との完走対応組とGeneRaxとの完走対応組が異なる場合がある。組別の母数・平均・区間はsummary.jsonを参照する。','',
        f'![Comparison](../benchmarks/results/{base.name}/comparison.png)','',
        '旧版は同じ入力と同じ時間・評価回数・SPR半径で再実行した。GeneRaxは独立した公式Debugビルド（-O3、assert有効）、CPU1worker。モデルの率の意味、転送先、探索アルゴリズム・停止基準は一致しないため、双方の生joint scoreを精度順位として使わない。','',
        f"Statuses: {summary['status_counts']}. Higher GeneRax candidates under aioi's fixed final parameters: {len(summary['search_misses'])}.",'',
        f'Raw results, run arguments, timings, parameter estimates, independent verification and provenance are retained in benchmarks/results/{base.name}/.']
    o.report.write_text('\n'.join(lines)+'\n');print(json.dumps({k:summary[k] for k in ['families','inputs','runs','status_counts']}))

if __name__=='__main__':main()
