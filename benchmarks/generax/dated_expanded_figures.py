"""Standalone scientific figures from frozen reviewed benchmark rows."""
import argparse
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def main():
 p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();s=json.loads((a.directory/'analysis.json').read_text());a.output.mkdir(parents=True,exist_ok=True);models=['DL','DTL','DTLX'];colors={'dated':'#24789c','undated':'#44484d','scaled':'#c47731'}
 plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':160})
 fig,axes=plt.subplots(2,3,figsize=(13,8),sharey='row',layout='constrained')
 for j,model in enumerate(models):
  for variant in ['dated','undated','scaled']:
   groups=[next(x for x in s['groups'] if x['method']==variant+'_'+model and x['species']==n and x['condition']=='correct') for n in [8,16,32]]
   for row,field,label in [(0,'median_wall','Whole-command wall (s)'),(1,'median_RSS_MiB','Peak RSS (MiB)')]:
    axes[row,j].plot([8,16,32],[x[field] for x in groups],{'dated':'o-','undated':'s--','scaled':'^:'}[variant],label=variant,color=colors[variant]);axes[row,j].set_yscale('log');axes[row,j].set_xticks([8,16,32]);axes[row,j].set_xlabel('Species');axes[row,j].set_ylabel(label);axes[row,j].grid(alpha=.2)
   axes[0,j].set_title(model)
  axes[0,j].legend()
 fig.suptitle('Correct-input scaling: all attempts, including partials/failures/timeouts\n32 / 32 / 8 families; 20 s and 6000 evaluation ceilings; consumed work differs',fontsize=13)
 for suffix in ['png','pdf']:fig.savefig(a.output/f'scaling.{suffix}')
 plt.close(fig)
 fig,axes=plt.subplots(3,3,figsize=(13,10),layout='constrained')
 for i,n in enumerate([8,16,32]):
  for j,model in enumerate(models):
   for k,variant in enumerate(['dated','undated','scaled']):
    g=next(x for x in s['groups'] if x['method']==variant+'_'+model and x['species']==n and x['condition']=='correct');bounds=g['missing_RF_range'];val=g['rf'];axes[i,j].vlines(k,*bounds,color=colors[variant],lw=7,alpha=.35,label='Missing RF bounds' if k==0 else None)
    if val is not None:axes[i,j].scatter(k,val,color=colors[variant],s=42,zorder=3)
    axes[i,j].text(k,1.04,f"{g['outputs']}/{g['eligible']}",ha='center',fontsize=9)
   axes[i,j].set_title(f'{n} species / {model}'+(' (stress)' if n==32 else ''));axes[i,j].set_xticks(range(3),['dated','undated','scaled']);axes[i,j].set_xlim(-.45,2.45);axes[i,j].set_ylim(-.025,1.12);axes[i,j].set_ylabel('Normalized unrooted RF');axes[i,j].grid(axis='y',alpha=.2)
 fig.suptitle('Dots: returned-tree RF; spans: missing-tree best/worst ranges\nCounts are output/eligible families; partial outputs included',fontsize=13)
 for suffix in ['png','pdf']:fig.savefig(a.output/f'accuracy-coverage.{suffix}')
 plt.close(fig)
 fig,axes=plt.subplots(3,3,figsize=(13,10),layout='constrained')
 for i,n in enumerate([8,16,32]):
  for j,model in enumerate(models):
   for k,variant in enumerate(['dated','undated','scaled']):
    g=next(x for x in s['groups'] if x['method']==variant+'_'+model and x['species']==n and x['condition']=='correct');bounds=g['missing_root_range'];val=g['root_accuracy'];axes[i,j].vlines(k,*bounds,color=colors[variant],lw=7,alpha=.35)
    if val is not None:axes[i,j].scatter(k,val,color=colors[variant],s=42,zorder=3)
    axes[i,j].text(k,1.04,f"{g['root_correct']}/{g['outputs']}/{g['eligible']}",ha='center',fontsize=9)
   axes[i,j].set_title(f'{n} species / {model}'+(' (stress)' if n==32 else ''));axes[i,j].set_xticks(range(3),['dated','undated','scaled']);axes[i,j].set_xlim(-.45,2.45);axes[i,j].set_ylim(-.025,1.12);axes[i,j].set_ylabel('Correct root fraction');axes[i,j].grid(axis='y',alpha=.2)
 fig.suptitle('Dots: returned-tree root accuracy; spans: missing-tree best/worst ranges\nCounts are correct roots / outputs / eligible families; partial outputs included',fontsize=13)
 for suffix in ['png','pdf']:fig.savefig(a.output/f'root-coverage.{suffix}')
 plt.close(fig)
 conditions=['young_dates','old_dates','species_speed','species_length_error','combined_error'];labels=['Young ages','Old ages','Species rate','Length noise','Combined']
 for metric,ci,ylabel,name in [('RF_delta','RF_delta_CI','RF change from correct input','RF-sensitivity'),('root_delta','root_delta_CI','Root accuracy change from correct input','root-sensitivity')]:
  fig,axes=plt.subplots(2,3,figsize=(14,8),sharey=True,layout='constrained')
  for i,n in enumerate([8,16]):
   for j,model in enumerate(models):
    ax=axes[i,j]
    for k,variant in enumerate(['dated','scaled']):
     for q,c in enumerate(conditions):
      x=next(x for x in s['sensitivities'] if x['species']==n and x['method']==variant+'_'+model and x['condition']==c and x['regime'] is None);value=x[metric];pos=q+(k-.5)*.18
      if value is not None:
       low,high=x[ci];ax.errorbar(pos,value,yerr=[[value-low],[high-value]],fmt='o' if variant=='dated' else 's',capsize=3,color=colors[variant],label=variant if q==0 else None)
       ax.annotate(str(x['pairs']), (pos,value),xytext=(0,8),textcoords='offset points',ha='center',fontsize=7,color=colors[variant])
    ax.axhline(0,color='#555',lw=.8);ax.set_xticks(range(len(labels)),labels,rotation=25,ha='right');ax.set_ylabel(ylabel);ax.set_title(f'{n} species / {model}');ax.grid(axis='y',alpha=.2)
    if i==0:ax.legend()
  fig.suptitle('Within-family input-error effects: returned pairs only\nExploratory 95% family bootstrap intervals; numbers are pair counts / 32',fontsize=13)
  for suffix in ['png','pdf']:fig.savefig(a.output/f'{name}.{suffix}')
  plt.close(fig)
 print('scientific figures written',a.output)
if __name__=='__main__':main()
