"""Static, exportable figure from frozen measured records (no tuning)."""
import collections, json, math, statistics, sys
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[2];base=Path(sys.argv[1]).resolve()
read=lambda p:json.loads(p.read_text())
a=read(base/'analysis.json');rows=read(base/'equal-work-results.json');families=collections.defaultdict(list);groups=collections.defaultdict(dict)
for r in rows:groups[r['dataset']][r['method']]=r
for g in groups.values():
    if all('metrics' in r for r in g.values()):families[g['baseline']['family']].append(math.log(g['reuse']['wall_seconds']/g['baseline']['wall_seconds']))
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none'})
fig,axes=plt.subplots(1,3,figsize=(13.4,6.2),gridspec_kw={'width_ratios':[1.15,1,1]})
ax=axes[0];names=sorted(families);ys=list(range(len(names)));xs=[math.exp(statistics.mean(families[f])) for f in names]
colors=['#4C78A8' if f.startswith('pure') else '#F58518' if f.startswith('dtlx') else '#54A24B' for f in names]
ax.scatter(xs,ys,c=colors,s=32);ax.axvline(1,color='0.5',linestyle='--',linewidth=1);ax.set_yticks(ys,names);ax.invert_yaxis();ax.grid(axis='x',alpha=.2)
ax.set_xlabel('Reuse / baseline wall time\n60,000 total evaluation allowance');ax.set_title('A. Exactly equal returned states\n104 inputs / 16 families',loc='left',weight='bold',fontsize=10)
ax.text(.02,-.37,f"Family geometric ratio {a['family_geometric_wall_ratio']:.3f}\n95% CI {a['CI95_family_wall_ratio'][0]:.3f}–{a['CI95_family_wall_ratio'][1]:.3f}",transform=ax.transAxes)
for ax,metric,suites,title in [(axes[1],'eta_MAE',['known-eta','pure-X1','DTLX'],'B. Eta estimation error'),(axes[2],'unrooted_RF',['all','pure-X1','DTLX','MSC'],'C. Tree error (normalized RF)')]:
    for i,suite in enumerate(suites):
        m=a['equal_time_paired_metrics'][suite]['metrics'][metric];lo,hi=m['CI95_delta'];center=m['delta']
        ax.errorbar(center,i,xerr=[[center-lo],[hi-center]],fmt='o',color='#4C78A8',capsize=4,markersize=6)
        ax.text(.03,i+.25,f"n={m['families']} families",fontsize=8,color='0.4',transform=ax.get_yaxis_transform())
    ax.set_yticks(range(len(suites)),suites);ax.set_ylim(len(suites)-.25,-.3);ax.axvline(0,color='0.5',linestyle='--',linewidth=1);ax.grid(axis='x',alpha=.2)
    ax.set_xlabel('Reuse minus baseline\nNegative = smaller error');ax.set_title(title+'\n2-second portfolio, 2 replicates',loc='left',weight='bold',fontsize=10)
fig.suptitle('DTLX: exact computation reuse, end-to-end speed and equal-time recovery',x=.01,ha='left',fontsize=14,weight='bold')
fig.text(.01,.015,'Paired 95% bootstrap intervals resample independent families; eta/site prefixes and timing replicates remain clustered.\nTime-limited results use an identical prespecified CLI portfolio; unfinished work is charged and earlier verified results retained.',fontsize=9,color='0.35')
fig.subplots_adjust(left=.08,right=.98,top=.76,bottom=.31,wspace=.55)
folder=ROOT/'docs/figures';folder.mkdir(exist_ok=True);png=folder/'dtlx_sequence_reuse.png';svg=folder/'dtlx_sequence_reuse.svg'
fig.savefig(png,dpi=180);fig.savefig(svg)
svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines())+'\n')
print(json.dumps({'png':str(png),'svg':str(svg)}))
