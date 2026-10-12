"""Fresh dense frozen-CLI / SciPy replay of diagnostic profile winners."""
import hashlib,json,math
from pathlib import Path
from collections import Counter
import numpy as np
from conditions_verify import independent_sequence
from dtlx_generate import dump
from dtlx_causes_scores import evaluate,reroots
from trees import parse,summary
out=Path('benchmarks/results/dtlx-cause-diagnostics');base=Path('benchmarks/results/dtlx-heldout');rank=json.loads((out/'six-rankings.json').read_text());scan=[json.loads(x) for x in (out/'six-scan.jsonl').read_text().splitlines()];data={d['id']:d for d in json.loads((base/'datasets.json').read_text())};checks=[]
data.update({d['id']:d for d in json.loads(Path('benchmarks/results/dtlx-mlmsc2-heldout/datasets.json').read_text())})
R=lambda text:tuple(sorted(tuple(sorted(c)) for c in summary(parse(text))[1]));maximum=0;seqmax=0
for item in rank:
 if item['sites']!=100 and not (item['sites']==500 and item['model']=='X_ml'):continue
 if 'size_selected' in item['model']:continue
 winner=item['winner'];row=next(x for x in scan if x['id']==winner['id']);s=next(x for x in row['sequences'] if x['alignment']==item['alignment']);text=next(t for t in reroots(s['tree']) if R(t)==R(winner['tree']));folder=out/'replay'/item['dataset']/item['model'];folder.mkdir(parents=True,exist_ok=True);tree=folder/'winner.nwk';tree.write_text(text+'\n');p=winner['parameters'];f=evaluate(data[item['dataset']],tree,dict(duplication=p['D'],transfer=p['T'],loss=p['L']),p['eta'],folder,'fresh')
 delta=abs(f['scores']['objective_value']-winner['objective']);maximum=max(maximum,delta);assert delta<1e-7,(item['dataset'],item['model'],delta)
 independent=independent_sequence(f,tree);seqdelta=abs(independent-f['scores']['log_sequence']);seqmax=max(seqmax,seqdelta);assert seqdelta<1e-7
 checks.append(dict(dataset=item['dataset'],model=item['model'],full_dense_joint_delta=delta,independent_sequence_delta=seqdelta))
# Replay cross-profile maxima for the larger loss and independent MSC gain.
for tag in ['large','gain','joint']:
 records=[json.loads(x) for x in (out/(tag+'-scan.jsonl')).read_text().splitlines()]
 key=json.loads((out/(tag+'-inputs.json')).read_text())['dataset']
 for row in records:
  s=row['sequences'][0]
  for model in ['DTL_ml','X_ml']:
   winner=max(row['roots'],key=lambda r:r['profiles'][model]['log_reconciliation'] if r['profiles'][model]['log_reconciliation'] is not None else -math.inf)
   p=winner['profiles'][model];text=next(t for t in reroots(s['tree']) if R(t)==R(winner['tree']));folder=out/'replay'/key/row['id']/model;folder.mkdir(parents=True,exist_ok=True);tree=folder/'winner.nwk';tree.write_text(text+'\n')
   f=evaluate(data[key],tree,dict(duplication=p['D'],transfer=p['T'],loss=p['L']),p['eta'],folder,'fresh')
   delta=abs(f['scores']['objective_value']-s['log_sequence']-p['log_reconciliation']);maximum=max(maximum,delta);assert delta<1e-7
   independent=independent_sequence(f,tree);seqdelta=abs(independent-f['scores']['log_sequence']);seqmax=max(seqmax,seqdelta);assert seqdelta<1e-7
   checks.append(dict(dataset=key,candidate=row['id'],model=model,full_dense_joint_delta=delta,independent_sequence_delta=seqdelta))
# Complete enumeration and mathematical audits are separate from global ML claims.
original=json.loads((base/'provenance.json').read_text());sourcechecks={f:hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in original['source_sha256'].items() if f.startswith(('src/','include/','cmake/','tests/'))};assert all(sourcechecks.values())
binaries={f:hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in original['executables_and_libraries_sha256'].items()};assert all(binaries.values())
inputchecks={}
for cohort in ['dtlx-heldout','dtlx-mlmsc2-heldout']:
 b=Path('benchmarks/results')/cohort;inputchecks[cohort]=all(hashlib.sha256((b/f).read_bytes()).hexdigest()==h for f,h in json.loads((b/'input-sha256.json').read_text()).items());assert inputchecks[cohort]
# Independent million-draw count-only sampler, with no native PGF involved.
audit=json.loads((out/'count-audit.json').read_text());mc=json.loads((out/'count-independent-million.json').read_text());n=mc['draws'];obs={int(k):v/n for k,v in mc['counts'].items()};sigma=0
for k,p in enumerate(audit['count_mass']):
 if p>0:
  z=abs(obs.get(k,0)-p)/math.sqrt(p*(1-p)/n);sigma=max(sigma,z);assert z<7
mass=sum(v for k,v in obs.items() if 6<=k<=22)
result=dict(status='passed',branch_and_rate_profile_replays=len(checks),maximum_dense_joint_delta=maximum,maximum_SciPy_sequence_delta=seqmax,unrooted_topologies=105,root_positions_each=9,rooted_topologies=945,alignment_profiles=12,continuous_global_optimum_certified=False,independent_count_draws=n,maximum_count_standardized_deviation=sigma,independent_range_frequency=mass,PGF_range_probability=audit['generating_count_range_probability'],native_and_tests_unchanged=sourcechecks,binaries_unchanged=binaries,old_cohort_inputs_unchanged=inputchecks,checks=checks)
dump(out/'verification.json',result);print(json.dumps({k:v for k,v in result.items() if k not in ['checks','native_and_tests_unchanged','binaries_unchanged']},indent=2))
