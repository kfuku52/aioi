"""Family-paired analysis; retains failures, partials, deadlines and bounds."""
import argparse
import collections
import csv
import json
import math
from pathlib import Path
import random
import statistics
from dated_expanded_study import METHODS,CONDITIONS

def avg(v):return statistics.mean(v) if v else None

def median(v):return statistics.median(v) if v else None

def by_status(rows):
 return {status:dict(n=len(sub),median_wall=median([r['wall_seconds'] for r in sub if 'wall_seconds' in r]),median_RSS_MiB=median([r['process_peak_rss_bytes']/2**20 for r in sub if r.get('process_peak_rss_bytes') is not None]),max_RSS_MiB=max([r['process_peak_rss_bytes']/2**20 for r in sub if r.get('process_peak_rss_bytes') is not None],default=None)) for status in ['success','partial','failed','timeout','late','missing'] if (sub:=[r for r in rows if r['status']==status])}

def interval(v,seed=451,draws=5000):
 if len(v)<2:return None
 rng=random.Random(seed);n=len(v);means=sorted(sum(rng.choice(v) for _ in range(n))/n for _ in range(draws))
 return [means[int(.025*draws)],means[int(.975*draws)]]

def summary(rows,eligible):
 data=[r for r in rows if r.get('metrics') is not None];counts=collections.Counter(r['status'] for r in rows);missing=eligible-len(data);errors=[r['metrics']['unrooted_rf_normalized'] for r in data];roots=[int(r['metrics']['root_correct']) for r in data]
 timing=[r['wall_seconds'] for r in rows if 'wall_seconds' in r];rss=[r['process_peak_rss_bytes']/2**20 for r in rows if r.get('process_peak_rss_bytes') is not None]
 rooted_errors=[r['metrics']['rooted_rf_normalized'] for r in data]
 dated=[r for r in data if r.get('time_state_counts')];same_ceiling=sum(sum(r['time_state_counts']['rates_internal'].values())>=10 for r in dated)
 return dict(runs=len(rows),eligible=eligible,outputs=len(data),statuses={s:counts[s] for s in ['success','partial','failed','timeout','late','missing']},status_resources=by_status(rows),rf=avg(errors),rf_CI=interval(errors),rooted_rf=avg(rooted_errors),rooted_rf_CI=interval(rooted_errors),root_correct=sum(roots),root_accuracy=avg(roots),root_CI=interval(roots),missing_RF_range=[sum(errors)/eligible,(sum(errors)+missing)/eligible] if eligible else None,missing_root_range=[sum(roots)/eligible,(sum(roots)+missing)/eligible] if eligible else None,median_wall=median(timing),median_RSS_MiB=median(rss),max_RSS_MiB=max(rss,default=None),evaluations_median=median([r['evaluations'] for r in data]),evaluations_range=[min([r['evaluations'] for r in data]),max([r['evaluations'] for r in data])] if data else None,fit_trials_zero=sum(r.get('fit_trials',0)==0 for r in data),fit_trials_positive=sum(r.get('fit_trials',0)>0 for r in data),eta_zero=sum(r.get('eta')==0 for r in data),eta_positive=sum((r.get('eta') or 0)>0 for r in data),dated_outputs=len(dated),dated_same_effective_ceiling_outputs=same_ceiling,max_final_halfstep_difference=max([abs(r['half_step_difference']) for r in data],default=None),success_only_outputs=sum(r['status']=='success' for r in data),success_only_rf=avg([r['metrics']['unrooted_rf_normalized'] for r in data if r['status']=='success']),success_only_root=avg([int(r['metrics']['root_correct']) for r in data if r['status']=='success']))

def paired(rows,left,right,condition,species):
 lookup={(r['family'],r['method']):r for r in rows if r['condition']==condition and r['species']==species};families=sorted({r['family'] for r in rows if r['condition']==condition and r['species']==species});rf=[];root=[];time=[];memory=[];returned_time=[];wins=ties=losses=0;RF_bounds=[0.,0.];root_bounds=[0.,0.]
 for f in families:
  a,b=lookup.get((f,left)),lookup.get((f,right))
  for bounds,metric in [(RF_bounds,'unrooted_rf_normalized'),(root_bounds,'root_correct')]:
   av=a['metrics'][metric] if a and a.get('metrics') is not None else None;bv=b['metrics'][metric] if b and b.get('metrics') is not None else None;bounds[0]+=(av if av is not None else 0)-(bv if bv is not None else 1);bounds[1]+=(av if av is not None else 1)-(bv if bv is not None else 0)
  if a and b and a.get('metrics') is not None and b.get('metrics') is not None:
   delta=a['metrics']['unrooted_rf_normalized']-b['metrics']['unrooted_rf_normalized'];rf.append(delta);root.append(int(a['metrics']['root_correct'])-int(b['metrics']['root_correct']));returned_time.append(math.log(a['wall_seconds']/b['wall_seconds']));wins+=delta<0;ties+=delta==0;losses+=delta>0
   if a['status']=='success' and b['status']=='success':time.append(math.log(a['wall_seconds']/b['wall_seconds']));memory.append(math.log(a['process_peak_rss_bytes']/b['process_peak_rss_bytes']))
 denom=len(families)
 return dict(left=left,right=right,condition=condition,species=species,total_families=denom,RF_pairs=len(rf),RF_delta=avg(rf),RF_delta_CI=interval(rf),missing_RF_delta_range=[x/denom for x in RF_bounds],root_delta=avg(root),root_delta_CI=interval(root),missing_root_delta_range=[x/denom for x in root_bounds],RF_wins_ties_losses=[wins,ties,losses],returned_time_pairs=len(returned_time),returned_geometric_wall_ratio=math.exp(avg(returned_time)) if returned_time else None,success_time_pairs=len(time),success_geometric_wall_ratio=math.exp(avg(time)) if time else None,success_wall_ratio_CI=[math.exp(x) for x in interval(time)] if len(time)>1 else None,success_geometric_memory_ratio=math.exp(avg(memory)) if memory else None)

def sensitivity(rows,method,condition,species,regime=None):
 lookup={(r['family'],r['condition']):r for r in rows if r['method']==method and r['species']==species and (regime is None or r['regime']==regime)};families=sorted({f for f,c in lookup});errors=[];roots=[];worse=better=tie=0
 for f in families:
  a,b=lookup.get((f,condition)),lookup.get((f,'correct'))
  if a and b and a.get('metrics') is not None and b.get('metrics') is not None:
   d=a['metrics']['unrooted_rf_normalized']-b['metrics']['unrooted_rf_normalized'];errors.append(d);roots.append(int(a['metrics']['root_correct'])-int(b['metrics']['root_correct']));worse+=d>0;better+=d<0;tie+=d==0
 return dict(method=method,condition=condition,species=species,regime=regime,total_families=len(families),pairs=len(errors),RF_delta=avg(errors),RF_delta_CI=interval(errors),root_delta=avg(roots),root_delta_CI=interval(roots),RF_better_tie_worse=[better,tie,worse])

def main():
 p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args();root=a.directory;data=json.loads((root/'datasets.json').read_text());rows=json.loads((root/'results.json').read_text());lookup={(r['family'],r['condition'],r['method']):r for r in rows}
 for d in data:
  for method in METHODS:
   if (d['family'],d['condition'],method) not in lookup:rows.append(dict(d,method=method,status='missing',metrics=None))
 assert len(rows)==len(data)*9
 groups=[]
 for n in [8,16,32]:
  for c in CONDITIONS if n<32 else ['correct']:
   eligible=sum(d['species']==n and d['condition']==c and d['copies']>=4 for d in data)
   for m in METHODS:groups.append(dict(species=n,condition=c,method=m,**summary([r for r in rows if r['species']==n and r['condition']==c and r['method']==m],eligible)))
 comparisons=[]
 for n in [8,16,32]:
  for c in CONDITIONS if n<32 else ['correct']:
   for model in ['DL','DTL','DTLX']:
    comparisons += [paired(rows,'dated_'+model,'undated_'+model,c,n),paired(rows,'scaled_'+model,'undated_'+model,c,n)]
 sensitivities=[sensitivity(rows,m,c,n,g) for n in [8,16] for c in CONDITIONS[1:] for m in METHODS for g in [None,'DL','DTL','DTLX','MSC']]
 regime_groups=[dict(species=n,regime=g,method=m,**summary([r for r in rows if r['species']==n and r['condition']=='correct' and r['regime']==g and r['method']==m],sum(d['species']==n and d['condition']=='correct' and d['regime']==g and d['copies']>=4 for d in data))) for n in [8,16,32] for g in ['DL','DTL','DTLX','MSC'] for m in METHODS]
 errors=collections.Counter(r.get('error','') for r in rows if r['status']=='failed');result=dict(suite='dated-exposure-expanded-v1',scheduled=len(rows),observed=sum(r['status']!='missing' for r in rows),statuses=dict(collections.Counter(r['status'] for r in rows)),independent_families=len({r['family'] for r in rows}),groups=groups,regime_groups=regime_groups,comparisons=comparisons,sensitivities=sensitivities,failure_messages=dict(errors),interval_definition='5000 family-paired percentile bootstrap,95% exploratory, no multiplicity adjustment; completion-pair scope, bounds show missing accuracy uncertainty')
 (root/'analysis.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
 def f(x):return 'NA' if x is None else f'{x:.5g}'
 lines=['# Expanded dated and species-branch exposure evaluation','',f"72 independent families, 8/16/32 species; 392 inputs, {len(rows)} scheduled runs. Statuses: {dict(collections.Counter(r['status'] for r in rows))}.",'','6 conditions share each of64 core families. Eight32-species families are a separate correct-input stress panel. Conditions are not independent replicates. JC300, same NJ start/mapping per family, ML, NNI/all roots, K4, root-eta profiles/sequence seeds off, 1 worker, 6000 total-count ceiling and20s whole-command deadline. These are shared ceilings, not equal consumed time/work.','', 'Only successful/partial in-deadline verified outputs have RF/root metrics. Timeout/failed/late/missing outputs have no imputed tree. Completion-pair intervals are exploratory; missing-RF/root ranges are algebraic worst/best ranges, not confidence intervals.','', '## Complete per-size/condition results','', '| Species | Condition | Method | success/partial/failed/timeout/late/missing | RF outputs/eligible | RF | RF missing range | Root correct fraction | Root missing range | Median wall s | Median RSS MiB |','|---:|---|---|---|---:|---:|---|---:|---|---:|---:|']
 for g in groups:lines.append(f"| {g['species']} | {g['condition']} | {g['method']} | "+'/'.join(str(v) for v in g['statuses'].values())+f" | {g['outputs']}/{g['eligible']} | {f(g['rf'])} | {g['missing_RF_range']} | {f(g['root_accuracy'])} | {g['missing_root_range']} | {f(g['median_wall'])} | {f(g['median_RSS_MiB'])} |")
 lines+=['','## Paired method differences','', 'RF delta is left minus right (negative favors left). Root delta is left minus right (positive favors left). Time ratios use all-success pairs only; failures remain in the preceding denominators.','', '| Species | Condition | Methods left/right | RF pairs/families | RF delta (95% interval) | Root delta (95% interval) | RF win/tie/loss | Success time pairs | Wall ratio |','|---:|---|---|---:|---|---|---|---:|---:|']
 for x in comparisons:lines.append(f"| {x['species']} | {x['condition']} | {x['left']}/{x['right']} | {x['RF_pairs']}/{x['total_families']} | {f(x['RF_delta'])} {x['RF_delta_CI']} | {f(x['root_delta'])} {x['root_delta_CI']} | {x['RF_wins_ties_losses']} | {x['success_time_pairs']} | {f(x['success_geometric_wall_ratio'])} |")
 lines+=['','## Within-family input-error sensitivity','', 'Positive RF delta is worse than correct input. Negative root delta is worse. Pairs require both outputs; absent pairs are shown rather than silently removed from population claims.','', '| Species | Condition | Method | Regime | Pairs/families | RF delta (95% interval) | Root delta (95% interval) | RF better/tie/worse |','|---:|---|---|---|---:|---|---|---|']
 for x in sensitivities:
  if x['regime'] is None or x['RF_better_tie_worse'][0] or x['RF_better_tie_worse'][2] or (x['root_delta'] is not None and x['root_delta']!=0):lines.append(f"| {x['species']} | {x['condition']} | {x['method']} | {x['regime'] or 'all'} | {x['pairs']}/{x['total_families']} | {f(x['RF_delta'])} {x['RF_delta_CI']} | {f(x['root_delta'])} {x['root_delta_CI']} | {x['RF_better_tie_worse']} |")
 lines+=['','## Fit progress and status-specific resources','','Fit trials count emitted parameter fitting trials; zero means the shared budget ended before any fitted trial was emitted. A valid partial tree does not establish full ML convergence. RSS is peak over the whole command, not only the final parameter grid.','','| Species | Condition | Method | Fitted trials zero/positive | eta zero/positive | Status | n | Median wall s | Median RSS MiB | Max RSS MiB |','|---:|---|---|---|---|---|---:|---:|---:|---:|']
 for g in groups:
  for status,x in g['status_resources'].items():lines.append(f"| {g['species']} | {g['condition']} | {g['method']} | {g['fit_trials_zero']}/{g['fit_trials_positive']} | {g['eta_zero']}/{g['eta_positive']} | {status} | {x['n']} | {f(x['median_wall'])} | {f(x['median_RSS_MiB'])} | {f(x['max_RSS_MiB'])} |")
 lines+=['','## Correct-input results by generating regime','','Each 8/16-species regime has8 independent families;32-species stress regimes have2. The numerical summary is descriptive at these sample sizes.','','| Species | Regime | Method | success/partial/failed/timeout/late/missing | Outputs/eligible | RF | Root correct/outputs | Median wall s | Median RSS MiB |','|---:|---|---|---|---:|---:|---:|---:|---:|']
 for g in regime_groups:lines.append(f"| {g['species']} | {g['regime']} | {g['method']} | "+'/'.join(str(v) for v in g['statuses'].values())+f" | {g['outputs']}/{g['eligible']} | {f(g['rf'])} | {g['root_correct']}/{g['outputs']} | {f(g['median_wall'])} | {f(g['median_RSS_MiB'])} |")
 lines+=['','## Numerical/runtime failures','',str(dict(errors)),'','Dated step ceiling is min(configured step, .025 / internal D+T+L). Halving configured .005 to .0025 leaves the entire grid unchanged if internal hazard >=10. The half-step comparison is an empirical check and can be vacuous in that domain; same-effective-ceiling output counts are retained in analysis.json. It is not a rigorous ODE error certificate. Fixed-rate extreme probes remain separate from primary rows.','','All raw commands, input hashes, executable/library/source hashes, native traces and whole-process RSS are preserved. Generator starts DTL at stem top while inference integrates a uniform origin; origin priors differ between dated and undated. MSC is an independent Kingman model, not an exact DTLX model. Cross-model likelihoods do not rank accuracy. No inferred-event history accuracy or maximum-target acceptance is claimed.']
 a.report.write_text('\n'.join(lines)+'\n')
 with (root/'results.csv').open('w',newline='') as out:
  writer=csv.DictWriter(out,fieldnames=['family','species','regime','scope','condition','method','status','reused','measured_at','wall_seconds','process_peak_rss_bytes','evaluations','fit_trials','eta','rf','rooted_rf','root_correct','error']);writer.writeheader()
  for r in rows:writer.writerow({**{k:r.get(k) for k in writer.fieldnames},'rf':r['metrics']['unrooted_rf_normalized'] if r.get('metrics') is not None else None,'rooted_rf':r['metrics']['rooted_rf_normalized'] if r.get('metrics') is not None else None,'root_correct':r['metrics']['root_correct'] if r.get('metrics') is not None else None})
 print(json.dumps(dict(statuses=result['statuses'],families=result['independent_families'],scheduled=len(rows))))
if __name__=='__main__':main()
