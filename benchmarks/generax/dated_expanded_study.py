"""Frozen expanded dated/exposure ML benchmark; no outcome-selected inputs."""
import argparse
import collections
import json
import math
import os
from pathlib import Path
import random
import shutil
import sys
import time
from dated_expanded_common import species_tree,species_nw,dtl,msc,x1,nw,leaves,write_gene_inputs,rf
from trees import parse
from fair_compare import execute,engine,host,sha,digest,inventory

METHODS=tuple(f'{v}_{m}' for v in ('dated','undated','scaled') for m in ('DL','DTL','DTLX'))
CONDITIONS=('correct','young_dates','old_dates','species_speed','species_length_error','combined_error')
RATES={'DL':(.18,0,.10),'DTL':(.15,.12,.10),'DTLX':(.15,.12,.10)}

def dump(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def read(p):return json.loads(p.read_text())

def setup(a):
 root=a.directory.resolve();assert not root.exists(),'preserve previous studies';root.mkdir(parents=True)
 protocol=dict(suite='dated-exposure-expanded-v1',date_local='2026-10-14',seed=a.seed,core_species=[8,16],core_families_per_regime_size=8,stress_species=32,stress_families_per_regime=2,independent_families=72,regimes=['DL','DTL','DTLX','MSC'],methods=list(METHODS),conditions=list(CONDITIONS),inputs=392,scheduled_runs=3528,admission='all generated nonempty families; empty-copy redraws logged, no minimum-copy/topology/accuracy selection',species_tree='independent random backward pair-coalescence topology with exp(k) waiting times; normalized crown1; not a fitted species tree',gene_sequence_model='JC300, independent internal b~Uniform(.015,.05), terminal b~Uniform(.08,.16), no gene clock tied to species times',simulation_origin='one copy at finite stem top age1.5 for DL/DTL/DTLX; MSC ancestral population extends beyond crown',inference_origin='uniform branch-time with stem.5 for dated; uniform species branches for undated; these origin priors differ and are not generator-point origins',generating_rates=RATES,generating_eta=.3,MSC_population=.35,sampling=1,date_error='internal ages power1.6 (young) or power.65 (old), crown1 and tip0 preserved',species_rate_error='independent lognormal sigma1.0 mean1 per non-root edge; multiplies true duration',branch_estimation_error='independent lognormal sigma.65 mean1 per non-root edge',combined='young dates plus the same species-rate and branch-estimation perturbations',stem=.5,wall_seconds=20,total_counted_ceiling=6000,search_cap=5971,root_search='all',topology_moves='nni',max_rounds=40,candidate_refinements=4,sequence_seed=False,root_eta_profile=False,parameter_mode='ml',repetitions=1,threads=1,comparison='same ceilings, unequal consumed work; accuracy excludes failed/timeout/late output with explicit denominators and missing-RF bounds',statistics='family-paired cluster bootstrap; conditions are dependent repetitions; exploratory95% intervals, no multiplicity or global optimization claim',large_scope='32-species stress correct-input only, separate from 8/16 sensitivity inference',numerical_policy='unchanged default dated max-step .005 and mandatory half-step verification; failures retained, no implicit fallback or accuracy-selected retry',resource_calibration='separate balanced 8/16/32 cases at cap40; default/half/quarter max-step probes; no accuracy metric used',event_accuracy='pending actual inferred histories; not estimated by inferred rate magnitude')
 dump(root/'protocol.json',protocol)
 scripts=[Path(__file__),Path(__file__).with_name('dated_expanded_common.py'),Path(__file__).with_name('fair_compare.py'),Path(__file__).with_name('trees.py')]
 provenance=dict(engine=engine(a.aioi),host=host(),python=sys.executable,python_version=sys.version,scripts={str(p.resolve()):sha(p) for p in scripts},native_source={str(p):sha(p) for folder in ['src','include'] for p in sorted(Path(folder).rglob('*')) if p.is_file()})
 dump(root/'provenance.json',provenance)
 snapshot=root/'source';snapshot.mkdir()
 for p in scripts:shutil.copy(p,snapshot/p.name)
 families=[];datasets=[]
 for n,count,scope in [(8,8,'core'),(16,8,'core'),(32,2,'stress')]:
  for regime in protocol['regimes']:
   for rep in range(count):
    family=f'{regime}-s{n}-{rep:02d}';seed=a.seed+n*10000+protocol['regimes'].index(regime)*1000+rep
    rng=random.Random(seed);s,sroot=species_tree(n,rng);attempts=[]
    if regime=='MSC':h=msc(s,sroot,rng,.35);mapping={x:x for x in leaves(h)};events=None
    else:
     while True:
      h,mapping,events=dtl(s,sroot,RATES[regime],rng,.5);attempts.append(dict(empty=h is None,events=events))
      if h is not None:break
    g=x1(h,.3,rng) if regime=='DTLX' else h;base=root/'data'/family;write_gene_inputs(base,g,mapping,rng,300)
    (base/'latent.nwk').write_text(nw(h)+'\n');dump(base/'histories.json',dict(attempts=attempts,events=events,latent=nw(h),observed=nw(g)));dump(base/'species-context.json',dict(nodes=s,root=sroot))
    perturb=random.Random(seed+100000000);speed=[math.exp(perturb.gauss(-.5,1.)) for _ in s];noise=[math.exp(perturb.gauss(-.65**2/2,.65)) for _ in s]
    families.append(dict(family=family,species=n,regime=regime,replicate=rep,scope=scope,copies=len(mapping),seed=seed,empty_attempts=sum(x['empty'] for x in attempts)))
    for condition in CONDITIONS if scope=='core' else ['correct']:
     folder=base/condition;folder.mkdir();ages=[x['age'] for x in s]
     if condition in ('young_dates','combined_error'):ages=[x**1.6 for x in ages]
     elif condition=='old_dates':ages=[x**.65 for x in ages]
     b=[0 if x['parent'] is None else s[x['parent']]['age']-x['age'] for x in s]
     if condition in ('species_speed','combined_error'):b=[v*w for v,w in zip(b,speed)]
     if condition in ('species_length_error','combined_error'):b=[v*w for v,w in zip(b,noise)]
     (folder/'time.nwk').write_text(species_nw(s,sroot,ages=ages)+'\n');(folder/'substitutions.nwk').write_text(species_nw(s,sroot,lengths=b)+'\n');dump(folder/'perturbations.json',dict(condition=condition,ages=ages,species_substitution_lengths=b,rate_multipliers=speed,length_multipliers=noise))
     datasets.append(dict(family=family,species=n,regime=regime,scope=scope,condition=condition,path=str(folder.relative_to(root)),copies=len(mapping)))
 dump(root/'families.json',families);dump(root/'datasets.json',datasets)
 assert len(families)==72 and len(datasets)==392
 dump(root/'input-sha256.json',{str(p.relative_to(root)):sha(p) for p in root.rglob('*') if p.is_file()})
 print(json.dumps(dict(families=len(families),inputs=len(datasets),scheduled_runs=len(datasets)*9,copies_min=min(x['copies'] for x in families),copies_max=max(x['copies'] for x in families))),flush=True)

def command(root,d,method,binary):
 folder=root/d['path'];base=folder.parent;variant,model=method.split('_');out=root/'runs'/d['family']/d['condition']/method
 args=[str(binary),'infer','--species-tree',str(folder/('time.nwk' if variant=='dated' else 'substitutions.nwk')),'--gene-tree',str(base/'initial.nwk'),'--alignment',str(base/'alignment.fa'),'--mapping',str(base/'mapping.tsv'),'--datatype','dna','--model','JC','--species-units','time' if variant=='dated' else 'substitutions','--reconciliation',model,'--parameter-mode','ml','--origin','uniform','--max-evaluations','5971','--max-rounds','40','--topology-moves','nni','--candidate-refinements','4','--sequence-seed','off','--root-eta-profile','off','--root-search','all','--root-support','off','--threads','1','--prefix',str(out/'result')]
 if variant=='dated':args+=['--stem-length','.5']
 if variant=='scaled':args+=['--undated-branch-model','scaled']
 return args,out

def run(a):
 root=a.directory.resolve();p=read(root/'protocol.json');v=read(root/'provenance.json');assert engine(a.aioi)==v['engine'] and host()==v['host']
 for name,h in v['scripts'].items():assert sha(name)==h,name
 for name,h in read(root/'input-sha256.json').items():assert sha(root/name)==h,name
 lock=root/'writer.lock';fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.write(fd,str(os.getpid()).encode());os.close(fd)
 try:
  rows=[]
  for i,d in enumerate(read(root/'datasets.json')):
   order=METHODS[i%9:]+METHODS[:i%9]
   for method in order:
    args,out=command(root,d,method,a.aioi.resolve());key=digest(dict(engine=v['engine'],host=v['host'],scripts=v['scripts'],inputs=sha(root/'input-sha256.json'),command=args,wall_seconds=p['wall_seconds']))
    reused=(out/'measurement.json').exists()
    if reused:
     r=read(out/'measurement.json');assert r['key']==key and all(sha(out/name)==h for name,h in r['inventory'].items()),'exact key/inventory required'
    else:
     r=execute(args,out,time.perf_counter()+p['wall_seconds']);r.update(key=key,command=args,inventory={str(q.relative_to(out)):sha(q) for q in out.rglob('*') if q.is_file()},measured_at=time.strftime('%Y-%m-%dT%H:%M:%S%z'))
     if r['status'] in ('success','partial') and not r['finished_before_deadline']:r['status']='late'
     dump(out/'measurement.json',r)
    row=dict(d,method=method,reused=reused,**r);row['metrics']=None;row['evaluations']=None
    record=out/'result.run.json'
    if r['status'] in ('success','partial') and record.exists():
     rec=read(record);row['metrics']=rf(parse((out.parents[2].parent/'data'/d['family']/'truth.nwk').read_text()) if False else parse((root/d['path']).parent.joinpath('truth.nwk').read_text()),parse(rec['outputs']['gene_tree_newick']));row['evaluations']=rec['search']['evaluations']+1+rec['parameter_diagnostics']['diagnostic_evaluations'];assert row['evaluations']<=p['total_counted_ceiling'];row['fit_trials']=rec['parameter_diagnostics']['trials'];row['half_step_difference']=rec['final_reconciliation_log_difference'];row['parameters']=rec['model']['dtl_parameters'];row['eta']=rec['model']['eta'];row['stop_reason']=rec['search']['stop_reason']
     if method.startswith('dated'):row['time_state_counts']=rec['numerical_reconciliation']
    elif r['status']=='failed':
     error=(out/'stderr.log').read_text().splitlines();row['error']=next((x for x in error if x.startswith('aioi:')),error[0] if error else 'unknown')
    rows.append(row);dump(root/'results.json',rows);print(json.dumps(dict(done=len(rows),total=p['scheduled_runs'],family=d['family'],condition=d['condition'],method=method,status=row['status'],wall=round(row['wall_seconds'],3),reused=reused)),flush=True)
  assert engine(a.aioi)==v['engine'];dump(root/'completion.json',dict(rows=len(rows),statuses=dict(collections.Counter(x['status'] for x in rows))))
 finally:lock.unlink()

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=['setup','run']);p.add_argument('--directory',type=Path,required=True);p.add_argument('--aioi',type=Path,required=True);p.add_argument('--seed',type=int,default=2026101421);a=p.parse_args();globals()[a.mode](a)
