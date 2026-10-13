"""Render all prespecified balanced sizes; tables retain the ladder cases."""
import json,sys
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[2]
path=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'benchmarks/results/root-stream-heldout/analysis.json'
a=json.loads(path.read_text());plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
fig,axs=plt.subplots(1,2,figsize=(10,4.4),layout='constrained');colors={'baseline':'#6b7280','stream':'#007f8b'}
scales={r['case']:r for r in a['scales']}
for method,label in [('baseline','Materialized'),('stream','Streamed')]:
    values=[scales[f's50-g{g}-balanced']['rows'][method]['process_peak_rss_bytes']/2**20 for g in [100,500,1000]]
    axs[0].plot([100,500,1000],values,marker='o',lw=2,color=colors[method],label=label)
    for g,y in zip([100,500,1000],values):
        offset=(14,21 if method=='baseline' else 5) if g==100 else (0,8)
        axs[0].annotate(f'{y:.1f}',(g,y),xytext=offset,textcoords='offset points',ha='left' if g==100 else 'center',fontsize=9)
axs[0].set(title='CLI root prefix: 50 species',xlabel='Gene tips',ylabel='Whole-process peak RSS (MiB)',ylim=(0,455));axs[0].legend(frameon=False)
k={r['case']:r for r in a['kernels']}
for method,label in [('legacy','Materialized'),('stream','Streamed')]:
    values=[k[f'g{g}-balanced-all'][method+'_rss']/2**20 for g in [100,500,1000]]
    axs[1].plot([100,500,1000],values,marker='o',lw=2,color=colors['baseline' if method=='legacy' else 'stream'],label=label)
    for g,y in zip([100,500,1000],values):
        offset=(14,21 if method=='legacy' else 5) if g==100 else (0,8)
        axs[1].annotate(f'{y:.1f}',(g,y),xytext=offset,textcoords='offset points',ha='left' if g==100 else 'center',fontsize=9)
axs[1].set(title='All-root generation: common core',xlabel='Gene tips',ylabel='Whole-process peak RSS (MiB)',ylim=(0,455))
for ax in axs:ax.set_xticks([100,500,1000]);ax.grid(axis='y',alpha=.2)
fig.suptitle('Sequential roots reduce candidate-tree storage',fontsize=13)
fig.supxlabel('Left: fixed rates/eta, branch off, 32 search trials + dense final check; partial inference.\nRight: balanced native trees, 1 warmup + 3 repeats; generation only. RSS includes allocator effects.',fontsize=8)
fig.savefig(ROOT/'docs/figures/root_stream_memory.png',dpi=180);fig.savefig(ROOT/'docs/figures/root_stream_memory.svg')
svg=ROOT/'docs/figures/root_stream_memory.svg'
svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines())+'\n')
