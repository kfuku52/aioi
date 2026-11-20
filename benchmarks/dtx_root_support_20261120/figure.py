"""Plot paired changes in event F1 with per-endpoint 95% family-bootstrap intervals."""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

out=Path(__file__).resolve().parents[2]/'docs/validation/dtx-root-support-20261120'
summary=json.loads((out/'summary.json').read_text())
fig,ax=plt.subplots(figsize=(7.3,3.6),layout='constrained')
labels=['Duplication (D)','Directed transfer (T2)','Discordance (X)']
series=[('primary','256 histories, 35%','#146957','o',.21),
        ('higher_draws','1,024 histories, 35%','#415d8f','s',0),
        ('majority','256 histories, 50%','#99612a','^',-.21)]
for method,label,color,marker,offset in series:
    for i,kind in enumerate(('D','T2','X')):
        stat=summary['contrasts'][method][kind]['f1']
        x=100*stat['change']
        lo,hi=[v*100 for v in stat['ci']]
        ax.errorbar(x,2-i+offset,xerr=[[x-lo],[hi-x]],fmt=marker,color=color,capsize=3,
                    markersize=5,label=label if i==0 else None)
ax.axvline(0,color='#6a6a6a',ls='--',lw=1,zorder=0)
ax.set_yticks([2,1,0],labels)
ax.set_ylim(-.55,2.55)
ax.set_xlabel('Change in F1 (percentage points)\n← fixed root better                 root mixture better →')
ax.set_title('Effect of root uncertainty on event calls across 600 families',loc='left',weight='bold')
ax.legend(frameon=False,loc='upper center',bbox_to_anchor=(.52,-.28),ncol=3,fontsize=8,
          handlelength=1,columnspacing=1)
ax.spines[['top','right','left']].set_visible(False)
ax.tick_params(axis='y',length=0)
ax.grid(axis='x',alpha=.15)
for ext in ('pdf','png'):fig.savefig(out/f'f1-by-event.{ext}',dpi=180,bbox_inches='tight')
