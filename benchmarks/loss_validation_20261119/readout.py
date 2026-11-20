"""Summarise the frozen comparisons and their paired family-bootstrap intervals."""
from collections import Counter, defaultdict
import csv
import gzip
import json
from pathlib import Path
import numpy as np

from histories import BASE, HERE, OUT, ROOT, lines, marginal, sha, triple

DRAWS=4000
THRESHOLD=json.loads((OUT/'threshold.json').read_text())['threshold']
SIX=['GeneRax_DL','GeneRax_DTL','aioi_DL','aioi_DLX','aioi_DTL','aioi_DTLX']


def indices(rows):
    rng=np.random.default_rng(2026111941)
    by=defaultdict(list)
    for i,r in enumerate(rows):by[(r.get('generator'),r.get('regime'))].append(i)
    return np.concatenate([rng.choice(ix,(DRAWS,len(ix))) for _,ix in sorted(by.items())],axis=1)


def ci(values):
    vals=np.array(values,dtype=float)
    vals=vals[np.isfinite(vals)]
    return np.quantile(vals,[.025,.975]).tolist() if len(vals) else [None,None]


def measures(triples):
    tp,fp,fn=np.moveaxis(triples,-1,0)
    with np.errstate(divide='ignore',invalid='ignore'):
        return dict(precision=tp/(tp+fp),recall=tp/(tp+fn),f1=2*tp/(2*tp+fp+fn))


def comparison(raw,rows):
    x=np.array(raw)
    sums=x.sum(0)
    point=measures(sums)
    bootstrap=measures(x[indices(rows)].sum(1))
    r=dict(n=len(rows),baseline_counts=sums[0].tolist(),candidate_counts=sums[1].tolist())
    for k,(base,can) in point.items():
        if np.isfinite(base) and np.isfinite(can):
            r[k]=dict(baseline=base,candidate=can,change=can-base,
                      ci=ci(bootstrap[k][:,1]-bootstrap[k][:,0]))
        else:r[k]=None
    return r


def support(rows):
    return comparison([[triple(r['truth_L'],r['base_L']),
                        triple(r['truth_L'],marginal(r,THRESHOLD) if THRESHOLD is not None else r['base_L'])]
                       for r in rows],rows)


def oracle(rows):
    eligible=[r for r in rows if r.get('oracle_status')=='success']
    return dict(status=dict(Counter(r.get('oracle_status') for r in rows)),
                loss=comparison([[triple(r['truth_L'],r['base_L']),r['oracle_L']] for r in eligible],eligible),
                T2=comparison([[r['base_T2'],r['oracle_T2']] for r in eligible],eligible))


def selection(rows):
    ix=indices(rows)
    values={k:np.array([r[k] for r in rows]) for k in ('nonempty','filtered','corrected')}
    summary={}
    for k,v in values.items():
        err=v-.35
        summary[k]=dict(mean=v.mean(),median=np.median(v),bias=err.mean(),mae=np.abs(err).mean(),
                        lower=int((v==0).sum()),upper=int(np.isclose(v,1.2).sum()))
    err=np.abs(values['corrected']-.35)-np.abs(values['filtered']-.35)
    marginal=values['filtered']-values['nonempty']
    z=np.array([r['z_mc_nonempty'] for r in rows])[:,:,7]
    exact=np.array([r['z_nonempty'][7] for r in rows])
    ess=np.array([r['effective_sample_sizes'] for r in rows])
    reps=np.array([r['replicate_fits'] for r in rows])
    ordinary_score=[]; corrected_score=[]
    for r in rows:
        ll=np.array(r['ll_filtered'],dtype=float)
        zc=np.mean(r['z_mc_filter'],axis=0)
        for normalizer,derivatives in ((r['z_nonempty'],ordinary_score),(zc,corrected_score)):
            val=ll-np.log(np.array(normalizer,dtype=float))
            derivatives.append((val[8]-val[6])/.1)
    return dict(n=len(rows),arms=summary,mae_change=err.mean(),mae_change_ci=ci(err[ix].mean(1)),
                filter_shift=marginal.mean(),filter_shift_ci=ci(marginal[ix].mean(1)),
                singleton_nonempty=sum(len(r['inputs'][0]['mapping'])==1 for r in rows),
                finite_difference_at_truth_mean=[float(np.mean(v)) for v in (ordinary_score,corrected_score)],
                ess_min=float(ess.min()),ess_median=float(np.median(ess)),
                replicate_diff_over_one_grid=int((np.abs(reps[:,1]-reps[:,0])>.050001).sum()),
                max_nonempty_error_at_truth=float(np.max(np.abs(exact-z.mean(axis=1)))),
                mean_nonempty_error_at_truth=float(np.mean(z.mean(axis=1)-exact)))


def six_table(confirmation, supported):
    by=defaultdict(list)
    with gzip.open(BASE/'family-metrics.csv.gz','rt') as f:
        for r in csv.DictReader(f):
            if r['panel']=='main':by[r['method']].append(r)
    with (OUT/'methods.csv').open('w',newline='') as out:
        w=csv.writer(out);w.writerow(['method','families','loss_tp','loss_fp','loss_fn','loss_precision','loss_recall','loss_f1','directional_T2_f1'])
        for m in SIX:
            arm=by[m]
            assert len({r['family'] for r in arm})==1200 and all(r['status']=='success' for r in arm)
            triples={k:np.sum([[int(r[f'{k}_{x}']) for x in ('tp','fp','fn')] for r in arm],0) for k in ('Lobs','T2')}
            l=measures(triples['Lobs']);t=measures(triples['T2'])['f1']
            w.writerow([m,len(arm),*triples['Lobs'],l['precision'],l['recall'],l['f1'],t])
            if m=='aioi_DTLX':
                assert triples['Lobs'].tolist()==supported['baseline_counts']
                w.writerow([m+' + marginal loss calls',len(confirmation),*supported['candidate_counts'],
                            *[supported[k]['candidate'] for k in ('precision','recall','f1')],t])


def plot(res,selected):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'Arial','font.size':9,'svg.fonttype':'none','pdf.fonttype':42,
                         'axes.spines.right':False,'axes.spines.top':False})
    fig,axs=plt.subplots(1,3,figsize=(11,3.6),gridspec_kw={'width_ratios':[1.05,1,1.25]})
    fig.subplots_adjust(left=.101,right=.985,top=.83,bottom=.24,wspace=.64)
    for ax,data,title,labels in [
        (axs[0],[res['oracle']['all']['loss']['recall'],res['oracle']['all']['loss']['precision'],res['oracle']['all']['T2']['f1']],
         'A   True loss propensity',['Loss recall','Loss precision','Transfer F1']),
        (axs[1],[res['support']['all'][k] for k in ('recall','precision','f1')],
         'B   Marginal loss calls',['Loss recall','Loss precision','Loss F1'])]:
        y=np.arange(len(labels))
        ax.axvline(0,color='#8c979b',ls='--',lw=.9)
        for i,v in enumerate(data):
            delta=v['change']*100; lo,hi=np.array(v['ci'])*100
            ax.errorbar(delta,i,xerr=[[delta-lo],[hi-delta]],fmt='o',color='#13756d',capsize=3,ms=5)
        ax.set_yticks(y,labels);ax.set_ylim(2.7,-.7)
        ax.set_xlabel('Change in percentage points\nHigher is better →')
        ax.set_title(title,weight='bold',fontsize=10,pad=13)
        ax.grid(axis='x',color='#e7ebed',lw=.65);ax.set_axisbelow(True)
    a=axs[2];series=[[r[k] for r in selected] for k in ('nonempty','filtered','corrected')]
    boxes=a.boxplot(series,showfliers=False,whis=1.5,widths=.52,patch_artist=True,
                    medianprops=dict(color='#273f49',linewidth=1.7))
    for patch,c in zip(boxes['boxes'],['#d2dbe1','#accac7','#d0bfdb']):patch.set_facecolor(c)
    cap=[n for line in boxes['whiskers'] for n in line.get_ydata()]
    a.set_ylim(min(cap)-.05,max(cap)+.07)
    a.axhline(.35,ls='--',color='#844493',lw=1)
    a.set_xticks([1,2,3],['Nonempty\nordinary','Filtered\nordinary','Filtered\ncorrected'])
    a.set_ylabel('Estimated loss propensity\nCloser to 0.35 is better')
    a.set_title('C   Family selection',weight='bold',fontsize=10,pad=13)
    fig.savefig(OUT/'loss-diagnostics.png',dpi=215)
    fig.savefig(OUT/'loss-diagnostics.pdf')
    plt.close(fig)


def main():
    sets={name:list(lines(OUT/(name+'.jsonl.gz'))) for name in
          ('development','confirmation','confirmation-audit','selection','selection-audit')}
    for n,data in sets.items():
        expected=120 if n=='development' else 128 if n.startswith('selection') else 1200
        assert len(data)==expected and all(r['status']=='success' for r in data)
    rows=sets['confirmation']
    assert {r['family'] for r in rows}=={r['family'] for r in sets['confirmation-audit']}
    arms={k:support([r for r in rows if k=='all' or r['regime']==k]) for k in ['all','S','DL','DTL','X','DLX','DTLX']}
    planned=[r for r in rows if r['oracle_planned']]
    assert len(planned)==400
    oracles={k:oracle([r for r in planned if k=='all' or r['regime']==k]) for k in ['all','DL','DTL','DLX','DTLX']}
    res=dict(threshold=THRESHOLD,oracle=oracles,support=arms,support_audit=support(sets['confirmation-audit']),
             selection=selection(sets['selection']),selection_audit=selection(sets['selection-audit']))
    six_table(rows,arms['all'])
    res['sources']={str(p.relative_to(ROOT)):sha(p) for p in
                    [HERE/'design.md',HERE/'numeric-audit.md',BASE/'protocol.json',BASE/'family-metrics.csv.gz',
                     HERE/'histories.py',HERE/'probe.cpp',HERE/'selection.py',Path(__file__).resolve()]}
    (OUT/'summary.json').write_text(json.dumps(res,indent=2,allow_nan=False)+'\n')
    plot(res,sets['selection'])

if __name__=='__main__':
    main()

