"""Prespecified small dated/species-substitution-exposure sensitivity pilot.

Development-only native-CLI benchmark. A finite-time Gillespie DTL sampler and
an independent Kingman MSC sampler create truth before inference. No latent
history truncation is used for likelihoods. Numerical guard failures are retained.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import statistics
import subprocess
import time
from fair_compare import execute, sha, host, engine, digest
from trees import nj_start, parse, metrics, summary

S=[('A',(),0),('B',(),0),('C',(),0),('D',(),0),('AB',(0,1),.5),('CD',(2,3),.5),('R',(4,5),1)]
P=[4,4,5,5,6,6,None]
VARIANTS=('dated','undated','scaled')
MODELS=('DL','DTL','DTLX')
CONDITIONS=('correct','young_dates','old_dates','species_speed_heterogeneity','species_length_error')
METHODS=tuple(f'{v}_{m}' for v in VARIANTS for m in MODELS)

def dump(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def nw(t):return t if isinstance(t,str) else '('+','.join(nw(x) for x in t)+')'
def gene_nw(t,root=True):return (t if isinstance(t,str) else '('+','.join(gene_nw(x,False) for x in t)+')')+(';' if root else ':0.15')
def leaves(t):return [t] if isinstance(t,str) else leaves(t[0])+leaves(t[1])

def x1(h,eta,rng):
    if isinstance(h,str):return h
    internal=[i for i in (0,1) if not isinstance(h[i],str)]
    if not internal or rng.random()>=eta:return tuple(x1(t,eta,rng) for t in h)
    i=rng.choice(internal);a,b=h[i];c=h[1-i];a,b,c=[x1(x,eta,rng) for x in (a,b,c)]
    return ((a,c),b) if rng.random()<.5 else ((b,c),a)

def dtl_sample(rates,rng):
    # Forward-time lineage tree from crown age1, one ancestral copy.
    nodes=[dict(children=[],sp=6)];active={0:6};events=[]
    lam,tau,mu=rates
    for high,low,branches in [(1,.5,[4,5]),(.5,0,[0,1,2,3])]:
        for g,e in list(active.items()):
            if S[e][2]==high and S[e][1]:
                del active[g]
                for child in S[e][1]:
                    k=len(nodes);nodes.append(dict(children=[],sp=child));nodes[g]['children'].append(k);active[k]=child
                events.append(dict(type='S',age=high,species=e))
        age=high
        while active:
            rate=(lam+mu+(tau if len(branches)>1 else 0))*len(active)
            wait=rng.expovariate(rate) if rate else math.inf
            if age-wait<=low:break
            age-=wait;g=rng.choice(list(active));e=active.pop(g);u=rng.random()*(lam+mu+tau)
            if u<mu:events.append(dict(type='L',age=age,species=e));continue
            recipient=e if u<mu+lam else rng.choice([b for b in branches if b!=e])
            for sp in (e,recipient):
                k=len(nodes);nodes.append(dict(children=[],sp=sp));nodes[g]['children'].append(k);active[k]=sp
            events.append(dict(type='D' if recipient==e else 'T',age=age,donor=e,recipient=recipient))
            if len(nodes)>10000:raise RuntimeError('simulation resource guard reached; no selected replacement')
    mapping={};counter=0
    def prune(g):
        nonlocal counter
        if g in active:
            counter+=1;label=f'g{counter}';mapping[label]=S[active[g]][0];return label
        parts=[x for c in nodes[g]['children'] if (x:=prune(c)) is not None]
        return None if not parts else parts[0] if len(parts)==1 else tuple(parts)
    return prune(0),mapping,events

def msc_sample(rng,N=1):
    active={i:[S[i][0]] for i in range(4)}
    for low,high in [(0,.5),(.5,1),(1,math.inf)]:
        if low:
            for e,(_,children,age) in enumerate(S):
                if children and age==low:active[e]=sum((active.pop(c) for c in children),[])
        for e in list(active):
            t=low
            while len(active[e])>1:
                k=len(active[e]);t+=rng.expovariate(k*(k-1)/(2*N))
                if t>=high:break
                a,b=rng.sample(active[e],2);active[e].remove(a);active[e].remove(b);active[e].append((a,b))
    return active[6][0]

def jc_sequences(t,rng,length=100):
    result={}
    def visit(t,seq):
        if isinstance(t,str):result[t]=seq;return
        decay=math.exp(-4*.15/3)
        for child in t:
            mutated=''.join(x if rng.random()<.25+.75*decay else rng.choice([b for b in 'ACGT' if b!=x]) for x in seq)
            visit(child,mutated)
    visit(t,''.join(rng.choice('ACGT') for _ in range(length)));return result

def setup(a):
    assert not a.directory.exists(),'preserve existing study'
    a.directory.mkdir(parents=True)
    protocol=dict(suite='dated-exposure-pilot-v1',seed=a.seed,created_local_date='2026-10-14',independent_families=4,regimes=['DL','DTL','DTLX','MSC'],conditions=list(CONDITIONS),methods=list(METHODS),condition_selection='metadata before generation, no accuracy-based selection',gene_substitution_lengths=.15,sites=100,species_dates='((A:0.5,B:0.5):0.5,(C:0.5,D:0.5):0.5)',date_error='both internal ages 0.5 -> 0.15 or 0.85, crown fixed1',species_speed_error='multipliers A=.25 B=4 C=.5 D=2 AB=1 CD=1',species_length_error='multipliers A=2 B=.5 C=1.5 D=.75 AB=.5 CD=2',origin='crown',stem=.5,rho=1,regime_rates={'DL':[.25,0,.2],'DTL':[.2,.15,.2],'DTLX':[.2,.15,.2]},generating_eta=.3,MSC_N=1,redraw='only zero observed copies, recording all attempts; no minimum-copy or RF admission rule',budget_seconds=60,total_trial_ceiling=20000,search_cap=19971,max_rounds=100,root_search='all',SPR_radius=5,candidate_refinements=8,sequence_seed='off',comparison='shared wall ceilings and total trial ceilings; consumed work differs; no cross-model LL accuracy ranking',event_accuracy='pending actual inferred history output',limitations='one family per regime: descriptive pilot only; no general accuracy, speed or robustness claim')
    # Freeze before generating any family.
    dump(a.directory/'protocol.json',protocol)
    dump(a.directory/'provenance.json',dict(binary=str(a.aioi.resolve()),sha256=sha(a.aioi),engine=engine(a.aioi),host=host(),source={str(p):sha(p) for folder in ['include','src','reference'] for p in sorted(Path(folder).rglob('*')) if p.is_file() and '__pycache__' not in str(p)},runner_sha256=sha(__file__)))
    rng=random.Random(a.seed);families=[];datasets=[]
    for regime in protocol['regimes']:
        attempts=[]
        if regime=='MSC':h=msc_sample(rng);mapping={x:x for x in leaves(h)};events=None
        else:
            while True:
                h,mapping,events=dtl_sample(protocol['regime_rates'][regime],rng);attempts.append(dict(empty=h is None,events=events))
                if h is not None:break
        g=x1(h,.3,rng) if regime=='DTLX' else h
        seq=jc_sequences(g,rng);base=a.directory/'data'/regime;base.mkdir(parents=True)
        (base/'truth.nwk').write_text(gene_nw(g)+'\n');(base/'latent.nwk').write_text(nw(h)+';\n')
        (base/'mapping.tsv').write_text('gene\tspecies\n'+''.join(f'{x}\t{mapping[x]}\n' for x in sorted(mapping)))
        (base/'alignment.fa').write_text(''.join(f'>{x}\n{seq[x]}\n' for x in sorted(seq)))
        # Single-copy/small-count cases are retained; metrics with no RF denominator are null.
        if len(seq)==1:start=next(iter(seq))+':0;'
        elif len(seq)==2:start='('+','.join(f'{x}:0.1' for x in seq)+');'
        else:start=nj_start(seq,a.seed+len(families))
        (base/'initial.nwk').write_text(start+'\n');dump(base/'histories.json',dict(attempts=attempts,events=events,latent=nw(h),observed=nw(g)))
        families.append(dict(family=regime,copies=len(seq),attempts=len(attempts)))
        for condition in CONDITIONS:
            folder=base/condition;folder.mkdir()
            ages=.15 if condition=='young_dates' else .85 if condition=='old_dates' else .5
            (folder/'time.nwk').write_text(f'((A:{ages},B:{ages})AB:{1-ages},(C:{ages},D:{ages})CD:{1-ages})R;\n')
            weights=[.5,.5,.5,.5,.5,.5]
            multipliers=[.25,4,.5,2,1,1] if condition=='species_speed_heterogeneity' else [2,.5,1.5,.75,.5,2] if condition=='species_length_error' else [1]*6
            weights=[x*y for x,y in zip(weights,multipliers)]
            (folder/'substitutions.nwk').write_text(f'((A:{weights[0]},B:{weights[1]})AB:{weights[4]},(C:{weights[2]},D:{weights[3]})CD:{weights[5]})R;\n')
            datasets.append(dict(family=regime,condition=condition,path=str(folder.relative_to(a.directory)),copies=len(seq)))
    dump(a.directory/'families.json',families);dump(a.directory/'datasets.json',datasets)
    # Independent sampler check in the analytic balanced quartet MSC limit.
    check=random.Random(a.seed+1);draws=20000;concordant=0
    for _ in range(draws):
        tree=msc_sample(check);_,_,splits,_=summary(parse(gene_nw(tree)));concordant+=('A','B') in splits
    expected=1-2*math.exp(-1)/3;se=math.sqrt(expected*(1-expected)/draws)
    assert abs(concordant/draws-expected)<5*se
    dump(a.directory/'MSC-sampler-audit.json',dict(draws=draws,expected=expected,observed=concordant/draws,standard_errors=(concordant/draws-expected)/se,scope='unrooted quartet zero-DTL Kingman limit; not a joint DTL+MSC oracle'))
    dump(a.directory/'input-sha256.json',{str(p.relative_to(a.directory)):sha(p) for p in a.directory.rglob('*') if p.is_file()})
    print(json.dumps(dict(families=families,inputs=len(datasets),scheduled_runs=len(datasets)*len(METHODS))))

def run(a):
    root=a.directory.resolve();protocol=json.loads((root/'protocol.json').read_text());provenance=json.loads((root/'provenance.json').read_text());assert engine(a.aioi)==provenance['engine'] and host()==provenance['host'] and sha(__file__)==provenance['runner_sha256'],'engine/host/runner differs from frozen suite'
    for path,expected in json.loads((root/'input-sha256.json').read_text()).items():assert sha(root/path)==expected,path
    results=[]
    for i,data in enumerate(json.loads((root/'datasets.json').read_text())):
        folder=root/data['path'];base=folder.parent;order=METHODS[i%9:]+METHODS[:i%9]
        for method in order:
            variant,model=method.split('_');out=root/'runs'/data['family']/data['condition']/method
            args=[str(a.aioi.resolve()),'infer','--species-tree',str(folder/('time.nwk' if variant=='dated' else 'substitutions.nwk')),'--gene-tree',str(base/'initial.nwk'),'--alignment',str(base/'alignment.fa'),'--mapping',str(base/'mapping.tsv'),'--datatype','dna','--model','JC','--reconciliation',model,'--parameter-mode','ml','--species-units','time' if variant=='dated' else 'substitutions','--origin','crown','--root-search','all','--max-evaluations','19971','--max-rounds','100','--topology-moves','spr','--spr-radius','5','--candidate-refinements','8','--sequence-seed','off','--root-support','off','--threads','1','--prefix',str(out/'result')]
            if variant=='dated':args.extend(['--stem-length','.5'])
            if variant=='scaled':args.extend(['--undated-branch-model','scaled'])
            execution_key=digest(dict(engine=provenance['engine'],host=provenance['host'],runner=provenance['runner_sha256'],command=args,inputs=sha(root/'input-sha256.json'),deadline=protocol['budget_seconds']))
            if (out/'result-record.json').exists():
                r=json.loads((out/'result-record.json').read_text());assert r['execution_key']==execution_key and r['command']==args and all(sha(out/p)==h for p,h in r['inventory'].items()),'exact output inventory required for reuse'
            else:
                r=execute(args,out,time.perf_counter()+protocol['budget_seconds']);r['command']=args;r['execution_key']=execution_key;r['inventory']={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file()};dump(out/'result-record.json',r)
            item=dict(data,method=method,**r)
            output=out/'result.run.json'
            if r['status'] in ('success','partial') and output.exists():
                record=json.loads(output.read_text());item['evaluations']=record['search']['evaluations']+record['parameter_diagnostics']['diagnostic_evaluations']+1;assert item['evaluations']<=20000
                item['metrics']=metrics(parse((base/'truth.nwk').read_text()),parse(record['outputs']['gene_tree_newick'])) if data['copies']>=4 else None
            else:item['metrics']=None
            results.append(item);dump(root/'results.json',results);print(data['family'],data['condition'],method,r['status'],round(r['wall_seconds'],3),flush=True)
    report(a)

def report(a):
    root=a.directory;data=json.loads((root/'datasets.json').read_text());saved=json.loads((root/'results.json').read_text()) if (root/'results.json').exists() else [];lookup={(r['family'],r['condition'],r['method']):r for r in saved}
    lines=['# Dated and species-substitution exposure pilot','', 'Frozen metadata suite dated-exposure-pilot-v1; 4 independent families, 20 paired inputs, 180 scheduled runs. One family per regime gives descriptive results only. All nine methods run on every input. Shared ceilings: 60 seconds, at most 20,000 counted evaluations; consumed time/work differ. No history accuracy is reported without inferred histories.','', '| Method | Success | Partial | Failed | Timeout | Missing | RF output denominator | Mean unrooted RF | Root correct | Median seconds | Median peak MiB |','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    def fmt(x):return 'NA' if x is None else f'{x:.6g}'
    for method in METHODS:
        rows=[lookup.get((d['family'],d['condition'],method),dict(status='missing',metrics=None)) for d in data];counts={s:sum(r['status']==s for r in rows) for s in ('success','partial','failed','timeout','missing')};valid=[r for r in rows if r.get('metrics')];times=[r['wall_seconds'] for r in rows if 'wall_seconds' in r];memory=[r['process_peak_rss_bytes']/2**20 for r in rows if r.get('process_peak_rss_bytes')]
        lines.append('| '+method+' | '+' | '.join(str(counts[s]) for s in counts)+f' | {len(valid)}/{len(rows)} | '+fmt(statistics.mean(r['metrics']['unrooted_rf_normalized'] for r in valid) if valid else None)+f" | {sum(r['metrics']['root_correct'] for r in valid)}/{len(valid)} | "+fmt(statistics.median(times) if times else None)+' | '+fmt(statistics.median(memory) if memory else None)+' |')
    lines+=['','All emitted successful/partial trees are included above; timeout/failed/missing outputs have no imputed RF. Conditions share the same families and alignments, so they are not independent replicates.','', '| Family | Condition | Method | Status | Unrooted RF | Root correct | Seconds | Peak MiB |','|---|---|---|---|---:|---|---:|---:|']
    for d in data:
        for method in METHODS:
            r=lookup.get((d['family'],d['condition'],method),dict(status='missing',metrics=None));m=r.get('metrics');lines.append(f"| {d['family']} | {d['condition']} | {method} | {r['status']} | {fmt(m['unrooted_rf_normalized'] if m else None)} | {m['root_correct'] if m else 'NA'} | {fmt(r.get('wall_seconds'))} | {fmt(r['process_peak_rss_bytes']/2**20 if r.get('process_peak_rss_bytes') else None)} |")
    (root/'comparison.md').write_text('\n'.join(lines)+'\n');print('report',root/'comparison.md')

def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['setup','run','report']);p.add_argument('--directory',type=Path,required=True);p.add_argument('--aioi',type=Path,required=True);p.add_argument('--seed',type=int,default=2026101401);a=p.parse_args();globals()[a.mode](a)
if __name__=='__main__':main()
