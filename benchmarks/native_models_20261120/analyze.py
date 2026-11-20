"""Compare frozen all-edge profiles and visualize deployment-specific wall costs."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'unrest_root_20261120'))
from panel import OUT,records,sha
from importlib.util import module_from_spec, spec_from_file_location

prior_spec=spec_from_file_location("prior_root_analysis",HERE.parent/"unrest_root_20261120/analyze.py")
prior=module_from_spec(prior_spec)
prior_spec.loader.exec_module(prior)
credit=prior.credit


def main():
    p=argparse.ArgumentParser()
    p.add_argument('directory',type=Path)
    d=p.parse_args().directory
    receipt=json.loads((d/'receipt.json').read_text())
    old_path=OUT/'root-profiles.jsonl.gz'
    assert sha(old_path)==receipt['reference'] and sha(d/'native-roots.jsonl.gz')==receipt['results']
    old={r['family']:r for r in records(old_path)}
    rows=records(d/'native-roots.jsonl.gz')
    assert len(rows)==660 and old.keys()=={r['family'] for r in rows}
    assert all(r['status']=='success' for r in rows)
    result={'inventory':dict(Counter(r['status'] for r in rows)),'panels':{}}
    differences=[];gradients=[];costs={arm:{k:[] for k in ('wall','cpu','rss')} for arm in ['native','iqtree']}
    rankings={'sequence':0,'joint':0}
    for r in rows:
        o=old[r['family']]
        r['panel']='General UNREST' if r['condition']=='general_UNREST' else 'Original panel'
        for fit,e in zip(r['edges'],o['edges'],strict=True):
            e['native']=fit[0]
            differences.append(fit[0]-e['unrest']);gradients.append(fit[1])
        for arm in ('native','unrest','cycle'):
            for suffix in ('','_joint'):
                r[arm+suffix]=credit(o['edges'],arm+suffix)
        for mode in rankings:
            def winners(arm):
                values=[(e[arm]+e['rec'] if e['rec'] is not None else -np.inf) if mode=='joint' else e[arm] for e in o['edges']]
                return set(np.flatnonzero(np.array(values)>=max(values)-1e-6))
            rankings[mode]+=int(winners('native')==winners('unrest'))
        for k in costs['native']:
            costs['native'][k].append(r['cost'][k])
            costs['iqtree'][k].append(o['cost']['unrest_joint'][k])
    for panel in ['Original panel','General UNREST','All']:
        group=[r for r in rows if r['panel']==panel or panel=='All']
        result['panels'][panel]=dict(n=len(group),correct={arm+suffix:sum(r[arm+suffix] for r in group)
            for arm in ('native','unrest','cycle') for suffix in ('','_joint')})
    result['all_top_splits_identical']=rankings
    result['wall_context']='Single native invocation per family versus archived separate IQ-TREE process per candidate root plus reconciliation; timings gathered on different runs.'
    result['median_costs']={arm:{k:float(np.median(a)) for k,a in c.items()} for arm,c in costs.items()}
    result['edges']=len(differences)
    result['native_minus_iq_logL']={k:float(fn(differences)) for k,fn in [('min',min),('median',np.median),('max',max)]}
    result['projected_gradient']={'max':max(gradients),'over_1e-4':sum(v>1e-4 for v in gradients)}
    (d/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    fig,axes=plt.subplots(1,3,figsize=(10.8,3.6),gridspec_kw={'width_ratios':[1.2,1.2,1]})
    arms=['cycle_joint','unrest_joint','native_joint']
    labels=['aioi\n3-cycle','IQ-TREE\nUNREST','aioi\nUNREST']
    colors=['#b9c5c9','#638496','#007a71']
    for ax,panel in zip(axes[:2],['Original panel','General UNREST']):
        stats=result['panels'][panel]
        values=[100*stats['correct'][a]/stats['n'] for a in arms]
        ax.bar(range(3),values,color=colors,width=.68)
        for i,v in enumerate(values):ax.text(i,v+2,f'{v:.1f}%',ha='center',fontsize=9)
        ax.set(xticks=range(3),xticklabels=labels,ylim=(0,100),title=f"{panel} (n = {stats['n']})",
               ylabel='Correct joint root (%) ↑ better')
    ax=axes[2]
    vals=[costs[arm]['wall'] for arm in ('iqtree','native')]
    boxes=ax.boxplot(vals,showfliers=False,whis=1.5,patch_artist=True,widths=.5)
    for box,col in zip(boxes['boxes'],colors[1:]):box.set_facecolor(col)
    for line in boxes['medians']:line.set_color('black')
    upper=max(max(w.get_ydata()) for w in boxes['whiskers'])
    ax.set(ylim=(0,upper*1.07),xticks=[1,2],xticklabels=labels[1:],ylabel='Wall time per family (s) ↓ better',
           title='All families (n = 660)')
    ax.set_xticklabels(['IQ-TREE UNREST\n1 run / root','aioi UNREST\n1 run / family'])
    for ax in axes:
        ax.spines[['right','top']].set_visible(False)
        ax.tick_params(axis='x',labelsize=9)
    fig.tight_layout()
    fig.savefig(d/'root-models.png',dpi=190)
    fig.savefig(d/'root-models.pdf')
    plt.close(fig)


if __name__=='__main__':
    main()
