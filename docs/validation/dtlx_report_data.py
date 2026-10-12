"""Post-timing report tables and scientific figure; primary protocol unchanged."""
import json,sys
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0,str(Path('benchmarks/generax').resolve()))
from dtlx_analyze import comparison,interval
from dtlx_generate import dump
base=Path('benchmarks/results/dtlx-heldout');bio=Path('benchmarks/results/dtlx-mlmsc2-heldout');rows=json.loads((base/'results.json').read_text());extra=json.loads((bio/'results.json').read_text());rng=np.random.default_rng(20261065)
cohorts=[]
for eta in [0,.05,.2,.5]:cohorts.append((f'X1 eta={eta}',[r for r in rows if r['suite']=='X1' and r['eta_true']==eta]))
for N in [.05,.5]:cohorts.append((f'MSC N={N}',[r for r in rows if r['suite']=='MSC' and f':N{N}:' in r['condition']]))
for c in [1,10]:cohorts.append((f'DTL+ILS c={c}',[r for r in extra if f':c{c}:' in r['condition']]))
summary=[]
for label,rr in cohorts:
    a={r['dataset']:r for r in rr if r['method']=='DTL'};b={r['dataset']:r for r in rr if r['method']=='DTLX'};pairs=[(a[k],b[k]) for k in sorted(a.keys()&b.keys())]
    result=comparison(rr,'DTL','DTLX',rng);result['label']=label
    groups=defaultdict(list)
    for x,y in pairs:groups[x['family']].append(float(y['metrics']['root_correct'])-float(x['metrics']['root_correct']))
    result['root_accuracy_delta_family_bootstrap_95']=interval([np.mean(v) for v in groups.values()],rng)
    result['native_runtime_ratio_median']=float(np.median([json.loads((Path(y['output_directory'])/'aioi.run.json').read_text())['runtime']['seconds']/json.loads((Path(x['output_directory'])/'aioi.run.json').read_text())['runtime']['seconds'] for x,y in pairs]))
    result['estimated_positive_T_DTL']=sum(x['estimated_model']['dtl_parameters']['transfer']>=1e-5 for x,y in pairs)
    result['estimated_positive_T_DTLX']=sum(y['estimated_model']['dtl_parameters']['transfer']>=1e-5 for x,y in pairs)
    summary.append(result)
dump(base/'report-table.json',summary)
fig,axes=plt.subplots(1,3,figsize=(13,5.8),gridspec_kw={'width_ratios':[1.8,1.8,1.2]});y=np.arange(len(summary))
for ax,key,ci,title in [(axes[0],'RF_delta','RF_delta_family_bootstrap_95','Unrooted RF difference (X - DTL)'),(axes[1],None,'root_accuracy_delta_family_bootstrap_95','Root accuracy difference (X - DTL)')]:
    values=np.array([r[key] if key else r['root_accuracy_second']-r['root_accuracy_first'] for r in summary]);bounds=np.array([r[ci] for r in summary]);colors=['#777777' if abs(v)<1e-12 else '#2d7f71' if v<0 else '#ba6635' for v in values] if key else ['#777777' if abs(v)<1e-12 else '#2d7f71' if v>0 else '#ba6635' for v in values]
    ax.axvline(0,color='#888888',lw=1);ax.errorbar(values,y,xerr=np.maximum(0,np.vstack([values-bounds[:,0],bounds[:,1]-values])),fmt='none',ecolor='#555555',capsize=3)
    ax.scatter(values,y,c=colors,s=42,zorder=3);ax.set_title(title,fontsize=11);ax.grid(axis='x',alpha=.15);ax.set_yticks(y, [r['label'] for r in summary] if ax is axes[0] else []);ax.invert_yaxis();ax.set_xlabel('Lower is better' if key else 'Higher is better')
values=np.array([r['median_wall_ratio'] for r in summary]);axes[2].barh(y,values,color='#536c88',height=.65);axes[2].axvline(1,color='#888888',lw=1);axes[2].set_yticks([]);axes[2].invert_yaxis();axes[2].set_title('Wall time ratio (X / DTL)',fontsize=11);axes[2].set_xlabel('Lower is better');axes[2].set_xlim(0,2.8)
for i,v in enumerate(values):axes[2].text(v+.04,i,f'{v:.2f}',va='center',fontsize=9)
for ax in axes:
    for line in [3.5,5.5]:ax.axhline(line,color='#dddddd',lw=.8)
    for spine in ['top','right']:ax.spines[spine].set_visible(False)
fig.suptitle('Frozen DTL vs DTLX: primary X1 / MSC and independent DTL + ILS supplement',fontsize=13)
fig.text(.5,.02,'Paired family bootstrap 95% intervals; 8 X1 histories, 4 MSC / 4 DTL+ILS families per biological condition. No pooled superiority claim.',ha='center',fontsize=9)
fig.tight_layout(rect=[0,.04,1,.95]);folder=Path('docs/figures');folder.mkdir(exist_ok=True);fig.savefig(folder/'dtlx-comparison.png',dpi=180);fig.savefig(folder/'dtlx-comparison.pdf');plt.close(fig)
# Independent local T/eta profiles: one panel per prespecified returned tree.
files=sorted((base/'profiles').glob('*.json'));fig,axes=plt.subplots(1,len(files),figsize=(13,4.1));profile_summary=[]
for ax,f in zip(axes,files):
    j=json.loads(f.read_text());points=j['points'];etas=sorted({p['eta'] for p in points});ts=sorted({p['transfer'] for p in points});scores=np.array([[next(p for p in points if p['eta']==e and p['transfer']==t)['log_reconciliation'] for e in etas] for t in ts],dtype=float);best=np.nanmax(scores);im=ax.imshow(scores-best,origin='lower',aspect='auto',cmap='viridis',vmin=-8,vmax=0);ax.set_xticks(range(len(etas)),[f'{v:.3g}' for v in etas],rotation=45);ax.set_yticks(range(len(ts)),[f'{v:.3g}' for v in ts]);ax.set_xlabel('eta');ax.set_ylabel('transfer propensity');ax.set_title(f.stem.replace('-n500-NJ',''),fontsize=9);fig.colorbar(im,ax=ax,label='Log likelihood - grid maximum',shrink=.8)
    best_point=max((p for p in points if p['log_reconciliation'] is not None),key=lambda p:p['log_reconciliation']);profile_summary.append(dict(dataset=f.stem,best_point=best_point,eta_backend_microbenchmark=j['eta_backend_microbenchmark'],kind=j['kind'],global_optimum_certified=False))
fig.suptitle('Fixed returned trees: D and L locally reoptimized at each T / eta point',fontsize=12);fig.tight_layout();fig.savefig(folder/'dtlx-profiles.png',dpi=180);fig.savefig(folder/'dtlx-profiles.pdf');plt.close(fig);dump(base/'profile-summary.json',profile_summary)
print(json.dumps([dict(label=r['label'],RF=[r['RF_first'],r['RF_second']],wins=r['second_wins'],losses=r['second_losses'],wall_ratio=r['median_wall_ratio']) for r in summary],indent=2))
