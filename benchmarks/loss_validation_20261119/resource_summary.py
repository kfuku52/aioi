"""Summarise measured paired search and support stages and render the resource figure."""
from collections import Counter
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from histories import OUT, lines, sha

LABELS=('DTLX','+ 256 histories','+ 1,024 histories')


def quantiles(x):
    return dict(median=float(np.median(x)),mean=float(np.mean(x)),
                p95=float(np.quantile(x,.95)),max=float(np.max(x)))


def extract(rows,field):
    search=np.array([r['search'][field] for r in rows],float)
    stages=np.array([[np.median([v[field] for v in r['support'][n]]) for r in rows] for n in ('256','1024')])
    if field=='rss':
        search/=2**20
        stages/=2**20
    return search,stages


def summarize(rows):
    result=dict(n=len(rows),metrics={})
    for field in ('wall','cpu','rss'):
        search,stages=extract(rows,field)
        block=dict(search=quantiles(search))
        for n,stage in zip(('256','1024'),stages):
            pipeline=np.maximum(search,stage) if field=='rss' else search+stage
            delta=pipeline-search
            block[n]=dict(pipeline=quantiles(pipeline),stage=quantiles(stage),
                    paired_delta=quantiles(delta),median_pair_ratio=float(np.median(pipeline/search)),
                    cohort_ratio=float(pipeline.sum()/search.sum()),families_increasing=int((delta>0).sum()))
            if field!='rss':block[n]['sum_task_seconds']=float(pipeline.sum())
        result['metrics'][field]=block
    return result


def box(ax,groups,labels,colours,unit):
    boxes=ax.boxplot(groups,orientation='horizontal',showfliers=False,whis=1.5,widths=.55,patch_artist=True,
                     medianprops=dict(linewidth=1.6,color='#213c49'))
    for b,c in zip(boxes['boxes'],colours):
        b.set_facecolor(c);b.set_edgecolor('#56707b')
    high=max(max(line.get_xdata()) for line in boxes['whiskers'])
    ax.set_xlim(0,high*1.05)
    ax.set_yticks(np.arange(1,len(labels)+1),labels)
    ax.invert_yaxis();ax.set_xlabel(unit+'  (lower is better)')
    ax.grid(axis='x',color='#e2e8e8',lw=.7);ax.set_axisbelow(True);ax.tick_params(axis='y',length=0)


def plot(rows):
    search,stage=extract(rows,'wall');ram,memory=extract(rows,'rss')
    active=np.array([r['loss']>0 for r in rows])
    plt.rcParams.update({'font.family':'Arial','font.size':8.2,'axes.spines.top':False,
                         'axes.spines.right':False,'axes.spines.left':False,'pdf.fonttype':42})
    fig,axes=plt.subplots(1,3,figsize=(11,3.1),gridspec_kw={'width_ratios':[1,1.1,1]})
    fig.subplots_adjust(left=.11,right=.985,top=.79,bottom=.22,wspace=.75)
    colours=['#cbd1d0','#92c5be','#4b9e92']
    box(axes[0],[search,search+stage[0],search+stage[1]],LABELS,colours,'Wall time (s)')
    axes[0].set_title('A   Search and loss reporting',weight='bold',loc='left',pad=12)
    box(axes[1],[stage[0,~active]*1000,stage[0,active]*1000,stage[1,~active]*1000,stage[1,active]*1000],
        ['256  ·  l = 0','256  ·  l > 0','1,024  ·  l = 0','1,024  ·  l > 0'],
        [colours[1],colours[1],colours[2],colours[2]],'Additional wall time (ms)')
    axes[1].set_title('B   Loss reporting alone',weight='bold',loc='left',pad=12)
    box(axes[2],[ram,np.maximum(ram,memory[0]),np.maximum(ram,memory[1])],LABELS,colours,'Peak RSS (MiB)')
    axes[2].set_title('C   Peak memory per family',weight='bold',loc='left',pad=12)
    for ext in ['png','pdf']:fig.savefig(OUT/f'loss-resources.{ext}',dpi=220)
    plt.close(fig)


if __name__=='__main__':
    meta=json.loads((OUT/'resource-protocol.json').read_text())
    path=OUT/'resource-families.jsonl.gz'
    assert sha(path)==meta['measurement_sha256']
    rows=list(lines(path))
    assert len(rows)==len({r['family'] for r in rows})==1200 and Counter(r['status'] for r in rows)=={'success':1200}
    for r in rows:
        assert all(len(r['support'][n])==3 for n in ('256','1024'))
        for x in [r['search'],*r['support']['256'],*r['support']['1024']]:
            assert x['wall']>0 and x['rss']>0 and x['cpu']>0
    subsets=dict(all=rows,positive=[r for r in rows if r['loss']>0],zero=[r for r in rows if r['loss']==0])
    output={k:summarize(v) for k,v in subsets.items()}
    (OUT/'resource-summary.json').write_text(json.dumps(output,indent=2,allow_nan=False)+'\n')
    plot(rows)

