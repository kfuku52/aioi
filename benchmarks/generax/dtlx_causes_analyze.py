"""Profiled topology rankings; exhaustive topology != certified continuous ML."""
import json,math
from pathlib import Path
from collections import defaultdict
from trees import parse,summary
from conditions_metrics import metrics
from dtlx_generate import dump
out=Path('benchmarks/results/dtlx-cause-diagnostics');base=Path('benchmarks/results/dtlx-heldout');scan=[json.loads(x) for x in (out/'six-scan.jsonl').read_text().splitlines()];assert len(scan)==105
U=lambda text:tuple(sorted(summary(parse(text))[2]));R=lambda text:tuple(sorted(tuple(sorted(c)) for c in summary(parse(text))[1]));assert len({U(s['sequences'][0]['tree']) for s in scan})==105
assert len({R(r['tree']) for s in scan for r in s['roots']})==945
rows=json.loads((base/'results.json').read_text());datasets={d['id']:d for d in json.loads((base/'datasets.json').read_text())};models=list(scan[0]['roots'][0]['profiles']);result=[];sequence_pairs=[]
for alignment in [s['alignment'] for s in scan[0]['sequences']]:
 eta=float(alignment.split('-')[0][3:]);sites=int(alignment.split('-')[1][1:]);key=f'x1-06-s8-eta{int(eta) if eta==0 else eta}-n{sites}-NJ';d=datasets[key];truth=Path(d['truth']).read_text();true_U=U(truth);true_R=R(truth)
 scores={s['id']:next(a for a in s['sequences'] if a['alignment']==alignment) for s in scan}
 seqwinner=max(scan,key=lambda s:scores[s['id']]['log_sequence']);seqmax=scores[seqwinner['id']]['log_sequence'];true_seq=next(scores[s['id']]['log_sequence'] for s in scan if U(s['sequences'][0]['tree'])==true_U)
 selected_models=['DTL_ml','X_ml','DTL_size_selected','X_size_selected']+[m for m in models if (m.startswith('X_fixed_eta_') or m.startswith('known_rates_eta_')) and abs(scan[0]['roots'][0]['profiles'][m]['eta']-eta)<1e-12]
 if eta==0:selected_models+=['known_rates_eta_0']
 for model in dict.fromkeys(selected_models):
  ranking=[]
  for s in scan:
   for root in s['roots']:
    p=root['profiles'][model];ll=p['log_reconciliation'];J=scores[s['id']]['log_sequence']+ll if ll is not None else -math.inf
    ranking.append(dict(id=s['id'],tree=root['tree'],objective=J,sequence=scores[s['id']]['log_sequence'],reconciliation=ll,parameters=p))
  ranking.sort(key=lambda x:x['objective'],reverse=True);winner=ranking[0];true_cases=[c for c in ranking if U(c['tree'])==true_U];true_best=max(true_cases,key=lambda c:c['objective']);true_root=next(c for c in true_cases if R(c['tree'])==true_R)
  observed=next(r for r in rows if r['dataset']==key and r['method']==('DTL' if model=='DTL_ml' else 'DTLX'))
  same_output=[c for c in ranking if R(c['tree'])==R(Path(observed['tree_path']).read_text())];profile_output=same_output[0]
  def safe(v):return v if math.isfinite(v) else None
  result.append(dict(dataset=key,alignment=alignment,eta_true=eta,sites=sites,model=model,winner=winner,winner_metrics=metrics(parse(truth),parse(winner['tree'])),best_true_unrooted=true_best,exact_true_root=true_root,winning_minus_best_true_unrooted=safe(winner['objective']-true_best['objective']),winning_minus_exact_true_root=safe(winner['objective']-true_root['objective']),true_unrooted_rank=1+sum(c['objective']>true_best['objective']+1e-6 for c in ranking),true_root_rank=1+sum(c['objective']>true_root['objective']+1e-6 for c in ranking),sequence_ML_RF=metrics(parse(truth),parse(scores[seqwinner['id']]['tree']))['unrooted_rf_normalized'],sequence_truth_gap=seqmax-true_seq,profiled_original_output=profile_output,winning_minus_original_output_profile=safe(winner['objective']-profile_output['objective']),continuous_optimum_certified=False))
 for method in ['DTL','DTLX']:
  observed=next(r for r in rows if r['dataset']==key and r['method']==method);u=U(Path(observed['tree_path']).read_text());s=next(s for s in scan if U(s['sequences'][0]['tree'])==u);ll=scores[s['id']]['log_sequence']
  sequence_pairs.append(dict(dataset=key,method=method,stored_sequence=observed['scores']['log_sequence'],profiled_sequence=ll,gain=ll-observed['scores']['log_sequence']))
# Convert nonfinite internal rank values to JSON null without interpreting them as zeros.
def finite(v):
 if isinstance(v,float) and not math.isfinite(v):return None
 if isinstance(v,list):return [finite(x) for x in v]
 if isinstance(v,dict):return {k:finite(x) for k,x in v.items()}
 return v
dump(out/'six-rankings.json',finite(result));dump(out/'sequence-fit-gaps.json',sequence_pairs)
for r in result:
 if r['sites']==100:print(r['alignment'],r['model'],'RF',r['winner_metrics']['unrooted_rf_normalized'],'true rank',r['true_unrooted_rank'],'gap',r['winning_minus_best_true_unrooted'],'winner vs stored',r['winning_minus_original_output_profile'])
