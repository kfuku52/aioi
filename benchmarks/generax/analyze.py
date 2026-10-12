"""Paired accuracy readout. All families retained; metrics do not use LL values."""
import argparse
import csv
import hashlib
import itertools
import json
from pathlib import Path
import statistics
import numpy as np

METRICS = ['unrooted_rf_normalized','rooted_rf_normalized','quartet_error','root_correct','rooted_tree_exact']
METHODS = ['initial_NJ','aioi_DL','aioi_DTL','aioi_DTLX_eta01','GeneRax_DL_fixed','GeneRax_DTL_fixed','GeneRax_DL_ml','GeneRax_DTL_ml']


def interval(values, seed=20261013):
    a = np.array(values,dtype=float); rng = np.random.default_rng(seed)
    means = a[rng.integers(0,len(a),(10000,len(a)))].mean(axis=1)
    return {'n':len(a),'mean':float(a.mean()),'ci95_bootstrap':list(map(float,np.quantile(means,[.025,.975])))}


def main():
    p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);o=p.parse_args();d=o.directory.resolve()
    rows=json.loads((d/'results.json').read_text()); datasets=json.loads((d/'datasets.json').read_text())
    assert len(rows)==len(datasets)*7
    assert len({(r['dataset'],r['method']) for r in rows})==len(rows)
    assert all(r['status'] in ['success','partial'] and 'metrics' in r for r in rows)
    augmented=rows+[{'dataset':x['id'],'family':x['family'],'regime':x['regime'],'sites':x['sites'],
                    'method':'initial_NJ','metrics':x['initial_metrics']} for x in datasets]
    groups=[];paired=[]
    for regime,sites in itertools.product(['DL','DTL'],[100,500]):
        records=[r for r in augmented if r['regime']==regime and r['sites']==sites]
        g={'regime':regime,'sites':sites,'methods':{}}
        for method in METHODS:
            selected=[r for r in records if r['method']==method];assert len(selected)==12
            g['methods'][method]={metric:interval([r['metrics'][metric] for r in selected]) for metric in METRICS}
            exact=[r['metrics']['root_correct'] for r in selected if r['metrics']['topology_exact']]
            g['methods'][method]['root_correct_given_exact_unrooted']={'n':len(exact),'fraction':statistics.mean(exact) if exact else None}
            if method!='initial_NJ':
                g['methods'][method]['wall_seconds_median']=statistics.median(r['wall_seconds'] for r in selected)
                g['methods'][method]['peak_rss_max_bytes']=max(r['peak_rss_bytes'] for r in selected)
        for a,b in [('aioi_DL','GeneRax_DL_fixed'),('aioi_DTL','GeneRax_DTL_fixed'),
                    ('aioi_DTL','GeneRax_DTL_ml'),('aioi_DTLX_eta01','GeneRax_DL_ml'),('aioi_DTLX_eta01','GeneRax_DTL_ml')]:
            aa={r['family']:r for r in records if r['method']==a};bb={r['family']:r for r in records if r['method']==b}
            assert aa.keys()==bb.keys()
            differences=[aa[f]['metrics']['unrooted_rf_normalized']-bb[f]['metrics']['unrooted_rf_normalized'] for f in sorted(aa)]
            paired.append({'regime':regime,'sites':sites,'a':a,'b':b,'metric':'unrooted_rf_normalized',
                'a_minus_b':interval(differences),'a_wins':sum(x<0 for x in differences),
                'ties':sum(x==0 for x in differences),'b_wins':sum(x>0 for x in differences)})
        groups.append(g)
    summary={'datasets':len(datasets),'independent_families':len({x['family'] for x in datasets}),
             'runs':len(rows),'successful':sum(r['status']=='success' for r in rows),
             'partial':sum(r['status']=='partial' for r in rows),
             'ci_method':'10000 paired family bootstrap draws within regime/length; seed 20261013; percentile 95%',
             'groups':groups,'paired':paired}
    (d/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    with (d/'accuracy.csv').open('w',newline='') as f:
        fields=['dataset','family','regime','sites','genes','method','status','unrooted_rf_normalized','rooted_rf_normalized','quartet_error','root_correct','rooted_tree_exact','wall_seconds','peak_rss_bytes']
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for r in rows: writer.writerow({k:(r['metrics'].get(k) if k in METRICS else r.get(k)) for k in fields})
    # Static, exportable scientific figure. Same axis across all four conditions.
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    shown=METHODS[1:]
    labels=['aioi DL','aioi DTL','aioi DTLX\neta=.1','GeneRax\nDL fixed','GeneRax\nDTL fixed','GeneRax\nDL ML','GeneRax\nDTL ML']
    colors=['#264653','#2a9d8f','#e9c46a','#f3a18c','#bc91a6','#e76f51','#914f70']
    fig,axes=plt.subplots(2,2,figsize=(12,7),sharey=True,constrained_layout=True)
    for ax,g in zip(axes.ravel(),groups):
        for i,m in enumerate(shown):
            stat=g['methods'][m]['unrooted_rf_normalized'];mu=stat['mean'];lo,hi=stat['ci95_bootstrap']
            ax.bar(i,mu,color=colors[i]);ax.errorbar(i,mu,yerr=[[max(0,mu-lo)],[max(0,hi-mu)]],fmt='none',color='#222',capsize=3)
        initial=g['methods']['initial_NJ']['unrooted_rf_normalized']['mean']
        ax.axhline(initial,linestyle='--',color='#444',linewidth=1,label='Initial NJ mean')
        ax.set_title(f"True {g['regime']}, {g['sites']} sites (12 families)")
        ax.set_xticks(range(len(shown)),labels,rotation=0,ha='center',fontsize=8)
        ax.set_ylim(0,.35);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
    axes[0,0].legend(fontsize=8)
    fig.supylabel('Mean normalized unrooted RF (lower is better)',fontsize=11)
    fig.suptitle('First independent simulation comparison: 8 species, JC69, full detection\nBootstrap intervals describe this small selected cohort; aioi model parameters are fixed',fontsize=11)
    fig.savefig(d/'accuracy.png',dpi=170);fig.savefig(d/'accuracy.svg');plt.close(fig)
    lines=['# First GeneRax accuracy comparison','',
        f"Measured 2026-10-11 on Apple M2 Max/macOS arm64: {len(rows)} single-family runs across 24 independent families, 48 paired-length inputs. This is a small pilot, not general biological validation.",'',
        'The product change adds bounded continuous substitution-branch coordinates, full-recompute rooted SPR, and all-edge root search. Fixed substitution/DTL/eta parameters are still required; this does not complete M1/M4. Adaptive root mode currently uses the same full scan as all mode. Candidate branch refinement is limited to the eight highest-scoring topology candidates, so stopping is heuristic.','',
        'AsymmeTree 2.3.2 independently simulates Yule species trees (8 species), continuous-time DL/DTL histories and JC69 sequences. Each regime has 12 accepted families, with 6–24 surviving genes, observable duplication, and observable HGT for DTL. Gene losses are unconstrained; the entire planted stem and complete event history are saved. HGT is nonreplacement between contemporaneous species. Detection is complete; no ILS or X1 is simulated. The 100-site alignment is the prefix of its paired 500-site alignment. The NJ initial tree uses sequences only and is rooted on a seeded random edge. Selection/rejections, seeds and all input hashes are preserved.','',
        'aioi DL/DTL and GeneRax fixed DL/DTL use d=0.1, l=0.2, t=0 for DL or 0.1 for DTL. These are undated dimensionless inference propensities, not the simulator’s continuous-time rates (D=L=0.35, T=0/0.35). aioi DTLX fixes eta=0.1. GeneRax ML modes additionally estimate D/L/T. JC has no free substitution parameter; both tools optimize substitution branch lengths.','',
        'All methods receive identical species trees, initial gene trees, alignments and gene/species mappings. One active family job/effective CPU worker is used; GeneRax spawns serial subprocess jobs with MPI disabled. Searches differ: aioi scans all SPR distances, with eight local branch refinements; GeneRax uses its standard maximum SPR radius 5. No equal-search-budget speed superiority is claimed. GeneRax’s default PARENTS transfer restriction allows descendant recipients, whereas aioi v0.3.0 excludes ancestors and descendants. The models’ recursion/label conventions and solvers also differ; raw joint LL values are never used to rank accuracy.','',
        'GeneRax 2.1.3 is pinned at 56f3ed0fb55a6e57397d2816348b70e4c31a3890 with recursive submodules recorded. Its source is unchanged. MPI is disabled. The official install script selects CMake’s Debug configuration while upstream forces -O3; this retains assertions. A preflight Release/NDEBUG build failed because SPR apply/rollback calls are inside assert expressions. Failed preflight outputs are retained separately and excluded from all results. The actual help and pinned argument-parser evidence are archived; the fixed-rate switch is verified by final rate files.','',
        'Accuracy below is normalized unrooted RF averaged per family (lower is better). Each table cell uses 12 independent families. The two alignment lengths reuse families and must not be treated as 48 independent replicates.','',
        '| True process / sites | Initial NJ | aioi DL | aioi DTL | aioi DTLX eta=.1 | GeneRax DL fixed | GeneRax DTL fixed | GeneRax DL ML | GeneRax DTL ML |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for g in groups: lines.append('| '+f"{g['regime']} / {g['sites']}"+' | '+' | '.join(f"{g['methods'][m]['unrooted_rf_normalized']['mean']:.3f}" for m in METHODS)+' |')
    lines+=['','Paired normalized-RF differences below are aioi minus GeneRax; negative favors aioi. Intervals are percentile bootstrap intervals over the 12 families, 10,000 draws, seed 20261013. They are exploratory intervals; no multiple-comparison significance claim is made.','',
        '| True process / sites | Pair | Mean difference [95% CI] | aioi wins / ties / GeneRax wins |','|---|---|---:|---:|']
    for x in paired:
        st=x['a_minus_b'];lo,hi=st['ci95_bootstrap'];lines.append(f"| {x['regime']} / {x['sites']} | {x['a']} vs {x['b']} | {st['mean']:+.3f} [{lo:+.3f}, {hi:+.3f}] | {x['a_wins']} / {x['ties']} / {x['b_wins']} |")
    lines+=['','The saved summary also reports rooted RF, exact quartet error (all quartets), root bipartition correctness, exact rooted-tree recovery, and root correctness conditional on exact unrooted topology. Root bipartition error can include topology error. Runtime/RSS are subprocess measurements from macOS time -l, with startup/output costs included; they are ancillary and were measured sequentially with no overlapping builds from this task. OS background activity was uncontrolled.','',
        f"All {summary['successful']} runs completed successfully; {summary['partial']} hit a search budget. No failed or partial run was silently excluded.",'',
        'Independent verification: DendroPy 5.0.8 agrees on 768 rooted/unrooted RF comparisons; 144 aioi final trees re-evaluate within 1.82e-12, all minimum schemas and monotone traces pass, and 96 GeneRax fixed-rate records match the requested values. A further 576 evaluations score GeneRax trees under the same aioi objective: 20 of 144 aioi model/input runs have a better GeneRax candidate, with maximum objective gain 7.312. This identifies actual search/branch-optimization gaps beyond differences between model definitions. It is not an accuracy claim based on cross-model LLs. See [verification](../benchmarks/results/generax-first/verification.json) and [same-model cross-scores](../benchmarks/results/generax-first/cross-scores.json).','',
        'D/T/L precision/recall and loss-versus-undetected calibration are not measured: aioi representative reconciliation/traceback remains unimplemented. Incomplete detection, ILS, true X1, rate heterogeneity, substitution misspecification, AA/codon, other CPUs/platforms and large families are outside this pilot. No broad accuracy or speed superiority follows from these results.','',
        'Evidence: [protocol](../benchmarks/results/generax-first/protocol.json), [raw CSV](../benchmarks/results/generax-first/accuracy.csv), [summary and paired intervals](../benchmarks/results/generax-first/summary.json), [all runs](../benchmarks/results/generax-first/results.json), [provenance](../benchmarks/results/generax-first/provenance.json), [figure](../benchmarks/results/generax-first/accuracy.png), [execution log](validation/generax/comparison.log).','',
        'Reproduce with the commands in [benchmarks/generax/README.md](../benchmarks/generax/README.md). Scientific references: [GeneRax, Morel et al. 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC8312565/), [GeneRax pinned source](https://github.com/BenoitMorel/GeneRax/tree/2.1.3), [AsymmeTree](https://github.com/david-schaller/AsymmeTree), [AsymmeTree 2.3.2 release](https://pypi.org/project/asymmetree/2.3.2/).','']
    Path('docs/accuracy_generax_first.md').write_text('\n'.join(lines))
    print(json.dumps({'runs':len(rows),'successful':summary['successful'],'partial':summary['partial'],
            'mean_RF':[{ 'condition':f"{g['regime']}/{g['sites']}",**{m:round(g['methods'][m]['unrooted_rf_normalized']['mean'],4) for m in METHODS}} for g in groups]},indent=2))

if __name__=='__main__':main()
