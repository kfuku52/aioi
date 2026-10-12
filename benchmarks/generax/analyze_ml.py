"""Prespecified family-paired accuracy and repeated end-to-end timing summary."""
import argparse,csv,itertools,json,math,random,statistics
from pathlib import Path

METHODS=['aioi_DL_ml','aioi_DTL_ml','aioi_DTLX_ml','GeneRax_DL_ml','GeneRax_DTL_ml']
METRICS=['unrooted_rf_normalized','rooted_rf_normalized','quartet_error','root_correct','rooted_tree_exact']
def interval(values,seed=20261016):
    rng=random.Random(seed);n=len(values)
    draws=sorted(statistics.mean(rng.choices(values,k=n)) for _ in range(10000))
    return {'n':n,'mean':statistics.mean(values),'ci95':[draws[249],draws[9749]]}
def main():
    p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);p.add_argument('--matched-only',action='store_true');p.add_argument('--report',type=Path,default=Path('docs/accuracy_generax_ml.md'));o=p.parse_args();base=o.directory
    rows=json.loads((base/'results.json').read_text());datasets=json.loads((base/'datasets.json').read_text())
    expected=len(datasets)*(3 if o.matched_only else len(METHODS))*3;assert len(rows)==expected,(len(rows),expected)
    assert all(r['status']=='success' for r in rows),'Keep and report incomplete cases before producing a successful-run summary'
    unique={};timing={}
    for d in datasets:
        for m in ([f'aioi_{d["regime"]}_ml','aioi_DTLX_ml',f'GeneRax_{d["regime"]}_ml'] if o.matched_only else METHODS):
            records=[r for r in rows if r['dataset']==d['id'] and r['method']==m]
            assert len(records)==3
            assert all(r['metrics']==records[0]['metrics'] for r in records),'Nonidentical accuracy across timing repetitions'
            unique[d['id'],m]=records[0];timing[d['id'],m]=statistics.median(r['wall_seconds'] for r in records)
    groups=[];pairs=[]
    for regime,sites in itertools.product(['DL','DTL'],[100,500]):
        selected=[d for d in datasets if d['regime']==regime and d['sites']==sites];g={'regime':regime,'sites':sites,'n':len(selected),'methods':{}}
        for m in ([f'aioi_{regime}_ml','aioi_DTLX_ml',f'GeneRax_{regime}_ml'] if o.matched_only else METHODS):
            g['methods'][m]={k:interval([unique[d['id'],m]['metrics'][k] for d in selected]) for k in METRICS}
            g['methods'][m]['wall_median_seconds']=statistics.median(timing[d['id'],m] for d in selected)
        g['initial_mean_RF']=statistics.mean(d['initial_metrics']['unrooted_rf_normalized'] for d in selected);groups.append(g)
        b=f'GeneRax_{regime}_ml'
        for a in [f'aioi_{regime}_ml','aioi_DTLX_ml']:
            diffs=[unique[d['id'],a]['metrics']['unrooted_rf_normalized']-unique[d['id'],b]['metrics']['unrooted_rf_normalized'] for d in selected]
            logs=[math.log(timing[d['id'],a]/timing[d['id'],b]) for d in selected]
            speed=interval(logs);pairs.append({'regime':regime,'sites':sites,'a':a,'b':b,'RF_a_minus_b':interval(diffs),
                'wins_ties_losses':[sum(x<0 for x in diffs),sum(x==0 for x in diffs),sum(x>0 for x in diffs)],
                'runtime_ratio_geomean':math.exp(speed['mean']),'runtime_ratio_ci95':[math.exp(x) for x in speed['ci95']]})
    aggregate=[]
    for strategy in ['model_matched','DTLX']:
        differences=[];logs=[]
        for family in sorted({d['family'] for d in datasets}):
            selected=[d for d in datasets if d['family']==family];assert len(selected)==2
            ds=[];ls=[]
            for d in selected:
                a=f'aioi_{d["regime"]}_ml' if strategy=='model_matched' else 'aioi_DTLX_ml';b=f'GeneRax_{d["regime"]}_ml'
                ds.append(unique[d['id'],a]['metrics']['unrooted_rf_normalized']-unique[d['id'],b]['metrics']['unrooted_rf_normalized'])
                ls.append(math.log(timing[d['id'],a]/timing[d['id'],b]))
            differences.append(statistics.mean(ds));logs.append(statistics.mean(ls))
        speed=interval(logs);aggregate.append({'strategy':strategy,'families':len(differences),'RF_a_minus_b':interval(differences),
            'runtime_ratio_geomean':math.exp(speed['mean']),'runtime_ratio_ci95':[math.exp(x) for x in speed['ci95']]})
    summary={'independent_families':len({d['family'] for d in datasets}),'inputs':len(datasets),'methods':METHODS,'matched_only':o.matched_only,'runs':len(rows),
             'successful':len(rows),'partial':0,'groups':groups,'paired':pairs,'aggregate':aggregate,
             'intervals':'10000 paired family bootstrap draws, seed 20261016; timing repeats and paired lengths are not independent samples'}
    (base/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    with (base/'accuracy.csv').open('w',newline='') as f:
        fields=['dataset','family','regime','sites','genes','method','repetition','status',*METRICS,'wall_seconds','peak_rss_bytes']
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for r in rows:writer.writerow({k:r['metrics'].get(k) if k in METRICS else r.get(k) for k in fields})
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,2,figsize=(11,7),sharey=True,constrained_layout=True)
    colors=['#264653','#2a9d8f','#d3ab39','#e76f51','#914f70'];labels=['aioi DL ML','aioi DTL ML','aioi DTLX ML','GeneRax DL ML','GeneRax DTL ML']
    maximum=max(v['unrooted_rf_normalized']['ci95'][1] for g in groups for v in g['methods'].values())
    def shown(g):return [f'aioi_{g["regime"]}_ml','aioi_DTLX_ml',f'GeneRax_{g["regime"]}_ml'] if o.matched_only else METHODS
    for ax,g in zip(axes.ravel(),groups):
        for i,m in enumerate(shown(g)):
            x=g['methods'][m]['unrooted_rf_normalized'];lo,hi=x['ci95'];mu=x['mean']
            ax.bar(i,mu,color=colors[i]);ax.errorbar(i,mu,yerr=[[max(0,mu-lo)],[max(0,hi-mu)]],fmt='none',color='#222',capsize=3)
        ax.axhline(g['initial_mean_RF'],color='#444',linestyle='--',linewidth=1,label='Initial NJ')
        ax.set_title(f"True {g['regime']}, {g['sites']} sites ({g['n']} families)");ax.set_xticks(range(len(shown(g))),['aioi matched ML','aioi DTLX ML','GeneRax matched ML'] if o.matched_only else labels,rotation=12,ha='right',fontsize=8)
        ax.set_ylim(0,max(.3,maximum*1.08));ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
    axes[0,0].legend(fontsize=8);fig.supylabel('Mean normalized unrooted RF (lower is better)')
    fig.suptitle('Frozen held-out ML comparison: 64 families, 8 species, JC69\nBoth tools estimate shared DTL propensities; DTLX also estimates eta',fontsize=11)
    fig.savefig(base/'accuracy.png',dpi=170);fig.savefig(base/'accuracy.svg');plt.close(fig)
    lines=['# Held-out ML comparison with GeneRax','',
        'Measured 2026-10-11 on Apple M2 Max/macOS arm64. The implementation and protocol were frozen before generating 64 new independent families (32 DL, 32 DTL; seed 20261015). Each family contributes paired 100/500-site alignments. ML methods, three timing repetitions: all runs successful, no failures or budget exclusions. All methods receive identical species trees, sequence-only NJ initial trees, alignments and mappings.','',
        'Implemented native C++20 ML for shared undated D/L/T, X1 eta, DNA HKY/GTR frequencies and exchangeabilities, Gamma shape and invariant fraction. JC has no free substitution parameter. A positive-rate fixed-model warmup (capped at five rounds) precedes alternating topology/parameter optimization. A short sequence-only internal start is also tested, with the input-start result retained and a shared likelihood-evaluation cap; bounded simplex handles correlated DTL parameters, followed by coordinate Brent refinement. Bounds and exact zero/one axes are explicit; subcritical feasibility is enforced. No hidden priors, model fallback or dummy scores are used.','',
        'Search now refines a union of joint, sequence, reconciliation and exploratory candidates, scans roots on shortlisted candidates, and verifies optimized single-edge spectral likelihoods with full CPU BEAGLE. Transition matrices are cached only when the model and branch length agree. Native partials/reconciliation are recomputed; no transactional partial/reconciliation cache or global optimum certificate is claimed.','',
        '| True process / sites | aioi matched ML | aioi DTLX ML | GeneRax matched ML |' if o.matched_only else '| True process / sites | aioi DL ML | aioi DTL ML | aioi DTLX ML | GeneRax DL ML | GeneRax DTL ML |',
        '|---|---:|---:|---:|' if o.matched_only else '|---|---:|---:|---:|---:|---:|']
    for g in groups:lines.append(f"| {g['regime']} / {g['sites']} | "+' | '.join(f"{g['methods'][m]['unrooted_rf_normalized']['mean']:.3f}" for m in shown(g))+' |')
    lines+=['','Values are mean normalized unrooted RF; lower is better. Rooted RF, quartet error and root/exact-tree accuracy are also saved. The prespecified primary comparison matches inference DL/DTL to the simulation regime for both tools. This known-regime stratification is an evaluation design, not automatic selection of the best method on each family. DTLX is a prespecified secondary comparison.','',
        '| Condition | Pair | RF difference [95% paired CI] | aioi wins / ties / losses | wall ratio aioi / GeneRax [95% CI] |',
        '|---|---|---:|---:|---:|']
    for x in pairs:
        st=x['RF_a_minus_b'];lo,hi=st['ci95'];sl,sh=x['runtime_ratio_ci95'];w,t,l=x['wins_ties_losses']
        lines.append(f"| {x['regime']} / {x['sites']} | {x['a']} vs {x['b']} | {st['mean']:+.4f} [{lo:+.4f}, {hi:+.4f}] | {w} / {t} / {l} | {x['runtime_ratio_geomean']:.3f} [{sl:.3f}, {sh:.3f}] |")
    lines+=['','RF differences are aioi minus GeneRax; negative favors aioi. Timing uses the median of three whole-command runs for each method/input, then paired log ratios across families. Both lengths are averaged within each family for the overall analysis; this avoids treating 128 inputs or 1920 runs as independent biological replicates. Intervals use 10,000 paired family bootstrap draws, seed 20261016; they are exploratory, without multiple-comparison adjustment.','']
    for x in aggregate:
        st=x['RF_a_minus_b'];lo,hi=st['ci95'];sl,sh=x['runtime_ratio_ci95']
        lines.append(f"Overall {x['strategy']} (64 families): RF difference **{st['mean']:+.4f} [{lo:+.4f}, {hi:+.4f}]**; wall ratio **{x['runtime_ratio_geomean']:.3f} [{sl:.3f}, {sh:.3f}]**.")
    lines+=['','| True process / sites | aioi matched median s | aioi DTLX median s | GeneRax matched median s |' if o.matched_only else '| True process / sites | aioi DL median s | aioi DTL median s | aioi DTLX median s | GeneRax DL median s | GeneRax DTL median s |',
            '|---|---:|---:|---:|' if o.matched_only else '|---|---:|---:|---:|---:|---:|']
    for g in groups:lines.append(f"| {g['regime']} / {g['sites']} | "+' | '.join(f"{g['methods'][m]['wall_median_seconds']:.3f}" for m in shown(g))+' |')
    lines+=['','Conditions and limits:','',
        '- Single effective CPU worker for both tools; MPI disabled in GeneRax; OMP/BLAS/Accelerate threads fixed to one. Runs are sequential with cyclic balanced method ordering; this task performs no overlapping builds, tests, generation or verification during measurements. OS background activity and CPU-core placement are uncontrolled. Both outputs and startup are included.',
        '- Both use maximum SPR radius 5, but candidate enumeration, scoring budgets and stopping criteria differ. aioi uses 500000 likelihood trials / 100 rounds and a joint shortlist of 24 plus other score/exploratory candidates. GeneRax uses its standard search. End-to-end achieved accuracy and runtime are compared, not equal numbers of likelihood calls.',
        '- GeneRax 2.1.3 is unchanged, pinned at 56f3ed0fb55a6e57397d2816348b70e4c31a3890. Its official installer uses Debug with upstream -O3/assertions; MPI is disabled. The prior Release/NDEBUG SPR failure is archived separately. No GPL/AGPL implementation is copied or linked into aioi.',
        '- DTL definitions differ: GeneRax PARENTS permits descendant recipients while aioi v0.3.0 excludes ancestors and descendants. DL has no transfer constraint difference. Raw cross-tool reconciliation/joint log likelihoods are never used to rank accuracy.',
        '- Independent AsymmeTree 2.3.2 simulates continuous-time D/L/T (0.35 each, T=0 for DL), nonreplacement contemporaneous transfer, complete detection and JC69 sequences. Selection is 6–24 observed genes, binary, observable duplication and observable HGT in DTL; all rejections and histories are kept. Undated inference propensities are not the simulator time rates.',
        '- Native DNA/ASRV parameter estimation is tested separately; this benchmark evaluates JC and therefore cannot establish its advantage on HKY/GTR/ASRV. No ILS, true X1, incomplete detection, AA/codon, dated likelihood, large families or other CPUs/platforms are covered. DTLX eta must not be interpreted as an ILS-rate estimate.',
        '- Some per-family rate estimates reach a numerical boundary or have flat conditional slices. These are reported; slices hold all other parameters fixed, are not profile likelihoods, and provide no confidence intervals. Representative reconciliation/event precision-recall, checkpoint/resume and the full output contract remain pending.','',
        'Evidence: [frozen evaluation protocol](../benchmarks/results/generax-ml-heldout/evaluation-protocol.json), [raw CSV](../benchmarks/results/generax-ml-heldout/accuracy.csv), [summary](../benchmarks/results/generax-ml-heldout/summary.json), [all runs](../benchmarks/results/generax-ml-heldout/results.json), [binary/source provenance](../benchmarks/results/generax-ml-heldout/provenance.json), [independent verification](../benchmarks/results/generax-ml-heldout/verification.json), [figure](../benchmarks/results/generax-ml-heldout/accuracy.png).','',
        'Primary sources: [GeneRax paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC8312565/), [pinned GeneRax source](https://github.com/BenoitMorel/GeneRax/tree/2.1.3), [AsymmeTree](https://github.com/david-schaller/AsymmeTree). Reproduction commands are in [benchmark README](../benchmarks/generax/README.md).','']
    o.report.write_text('\n'.join(lines).replace('generax-ml-heldout/',base.name+'/').replace('seed 20261015',f'seed {json.loads((base/"evaluation-protocol.json").read_text())["heldout_seed"]}').replace('1920 runs',f'{len(rows)} runs'));print(json.dumps({'runs':len(rows),'aggregate':aggregate},indent=2))
if __name__=='__main__':main()
