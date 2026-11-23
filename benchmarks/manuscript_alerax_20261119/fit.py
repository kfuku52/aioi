"""Additional one-family AleRax arm for the locked manuscript confirmation."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import fcntl
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import signal
import statistics
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / 'docs/validation/manuscript-confirmation-20261119'
OUT = ROOT / 'docs/validation/manuscript-alerax-20261119'
sys.path.insert(0, str(HERE.parent / 'generax'))
from trees import canonical_split, leaf_sets, parse, summary
from event_accuracy import generax_events

NGEN = 12000
DRAWS = 64
LIMIT = 120
DIGESTS = {'inputs.jsonl.gz':'c116486d1b13136fedcdde30dea676c1aeeb55b4a4e67b03f6079ae5484ea8cc',
           'protocol.json':'df36ba21a9654fb04a1fa05e22f7d279059aa73f7570e61676c92839460415bb',
           'family-metrics.csv.gz':'329f1500ec78dd3763a978d4ae35a5214a92ef64c3f9392b3dd3a125b4303871',
           'summary.json':'b9c9904ea3d972e07783919adb92fee90b073e59abb2f0c12f111614fc23b63f'}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def splits(tree):
    taxa,clades = leaf_sets(parse(tree))
    return frozenset(canonical_split(c,taxa) for c in clades.values() if 1 < len(c) < len(taxa)-1)

def unroot(tree):
    nodes,root = parse(tree)
    a,b = nodes[root]['children']
    if not nodes[a]['children']:
        a,b = b,a
    def subtree(i,length):
        n = nodes[i]
        text = '('+','.join(subtree(c,nodes[c]['length']) for c in n['children'])+')' if n['children'] else n['label']
        return text+':'+format(length,'.17g')
    parts = [subtree(c,nodes[c]['length']) for c in nodes[a]['children']]
    parts.append(subtree(b,nodes[a]['length']+nodes[b]['length']))
    return '('+','.join(parts)+');'

def write_inputs(root,c):
    names = sorted(c['mapping'])
    seq = {p.splitlines()[0]:''.join(p.splitlines()[1:]) for p in c['fasta'].split('>') if p}
    assert set(seq)==set(names) and all(re.fullmatch(r'[A-Za-z0-9]+',k) for k in names)
    assert {len(s) for s in seq.values()} == {1000}
    matrix = '\n'.join(n+' '+seq[n] for n in names)
    seed = c['seed']%1900000000+1
    tree = unroot(c['initial'])
    assert splits(tree)==splits(c['initial'])
    (root/'input.nex').write_text(f"""#NEXUS
begin data; dimensions ntax={len(names)} nchar=1000; format datatype=dna; matrix
{matrix}
;end;
begin trees; tree init = [&U] {tree} end;
begin mrbayes;
 set autoclose=yes nowarn=yes seed={seed} swapseed={seed+37};
 lset nst=1 rates=equal; prset statefreqpr=fixed(equal);
 mcmcp nruns=2 nchains=1 ngen={NGEN} samplefreq=50 printfreq={NGEN} diagnfreq={NGEN} nperts=0 filename=m;
 startvals tau=init v=init;
 mcmc;
end;
""")
    (root/'species').write_text(c['species']+'\n')
    (root/'mapping').write_text(''.join(f'{k} {c["mapping"][k]}\n' for k in names))
    (root/'families').write_text('[FAMILIES]\n- family\ngene_tree = posterior\nmapping = mapping\n')
    return seed

def ess(values):
    n = len(values)
    m = statistics.mean(values)
    v = [x-m for x in values]
    variance = sum(x*x for x in v)
    if variance<=0:return 0.
    total = 0.
    for lag in range(0,n-1,2):
        pair = sum(sum(v[i]*v[i+k] for i in range(n-k))/variance for k in (lag,lag+1))
        if pair<=0:break
        total += pair
    return min(n,n/max(1,2*total-1))

def posterior(root,c):
    runs=[];freq=[];diagnostics=[];raw=[]
    transform=re.compile(r'(?<=[(,])(\d+)(?=:)')
    for run in (1,2):
        t=(root/f'm.run{run}.t').read_text()
        trans=re.search(r'\btranslate\s+(.*?);',t,re.S|re.I).group(1)
        names=dict(s.strip().split() for s in trans.split(','))
        assert set(names.values())==set(c['mapping'])
        retained=[];counts=Counter();cached={}
        for gen,tree in re.findall(r'tree gen\.(\d+) = \[&U\] ([^;]+;)',t):
            gen=int(gen)
            if 0<gen<=NGEN//4:continue
            tree=transform.sub(lambda m:names[m[0]],tree)
            topology=re.sub(r':[-+.\deE]+','',tree)
            if topology not in cached:cached[topology]=splits(topology)
            if gen==0:
                assert cached[topology]==splits(c['initial'])
                continue
            retained.append(topology);counts.update(cached[topology])
        pars=(root/f'm.run{run}.p').read_text().splitlines()
        hdr=next(i for i,s in enumerate(pars) if s.lstrip().startswith('Gen'))
        fields=pars[hdr].split()
        traces=[[float(x) for x in row.split()] for row in pars[hdr+1:] if row.strip() and int(row.split()[0])>NGEN//4]
        assert len(traces)==len(retained)==180
        diagnostics.append({k:ess([row[fields.index(k)] for row in traces]) for k in ('lnLike','TL')})
        runs.extend(retained);freq.append({k:n/len(retained) for k,n in counts.items()})
        raw.append(dict(trees=retained,parameters=pars))
    deviations=[abs(freq[0].get(k,0)-freq[1].get(k,0))/math.sqrt(2)
                for k in (freq[0].keys()|freq[1].keys()) if max(f.get(k,0) for f in freq)>=.1]
    asdsf=statistics.mean(deviations) if deviations else 0.
    (root/'posterior').write_text('\n'.join(runs)+'\n')
    return dict(asdsf=asdsf,ess=diagnostics,qualified=asdsf<=.05 and all(x>=50 for d in diagnostics for x in d.values())),raw

def sample_history(root):
    loc=root/'ale/reconciliations/all'
    trees=(loc/'family_samples.newick').read_text().splitlines()
    assert len(trees)==DRAWS
    unique={}; index=[]; support={}; topologies=[]
    for i,tree in enumerate(trees):
        xml=loc/f'family_sample_{i}.xml';ec=loc/f'family_eventCounts_{i}.txt'
        x=xml.read_text(); counts=ec.read_text()
        h=hashlib.sha256((x+'\0'+counts).encode()).hexdigest()
        if h not in unique:
            unique[h]=dict(xml=x,counts=counts,events=generax_events(xml,ec))
        events=unique[h]['events']
        for kind,values in events.items():
            counter=support.setdefault(kind,Counter())
            for sig,mult in Counter(values).items():
                counter.update((sig,k) for k in range(1,mult+1))
        index.append(h)
        topologies.append(summary(parse(tree))[2])
    marginal={k:sorted(sig for (sig,j),n in z.items() if n>DRAWS//2) for k,z in support.items()}
    split_count=Counter(s for topo in topologies for s in topo)
    # All sampled trees on these leaves are fully bifurcating.
    medoid=max(range(DRAWS),key=lambda j:sum(split_count[s] for s in topologies[j]))
    return dict(tree=trees[medoid],medoid=medoid,events=marginal,trees=trees,index=index,records=unique)

def stage(cmd,root,deadline):
    start=time.monotonic()
    with (root/'stdout').open('w') as out,(root/'stderr').open('w') as err:
        with subprocess.Popen(['/usr/bin/time','-l',*cmd],cwd=root,stdout=out,stderr=err,start_new_session=True,
                              env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1')) as p:
            try: code=p.wait(timeout=max(0,deadline-time.monotonic()))
            except subprocess.TimeoutExpired:
                os.killpg(p.pid,signal.SIGKILL);p.wait();raise
    output=(root/'stdout').read_text(errors='replace')
    err=(root/'stderr').read_text(errors='replace')
    if code or 'Error in command' in output:raise RuntimeError((output+'\n'+err)[-2200:])
    cpu=re.search(r'([\d.]+) real\s+([\d.]+) user\s+([\d.]+) sys',err)
    rss=re.search(r'(\d+)\s+maximum resident set size',err)
    assert cpu and rss,(output[-300:],err[-1800:])
    return dict(wall=time.monotonic()-start,cpu=float(cpu[2])+float(cpu[3]),rss_bytes=int(rss[1]))

def run(c,mb,ale):
    start=time.monotonic();cs=time.thread_time()
    out=dict(family=c['family'],stages={})
    with TemporaryDirectory(prefix='aioi-al-') as name:
        root=Path(name)
        try:
            seed=write_inputs(root,c)
            out['stages']['MrBayes']=stage([mb,'input.nex'],root,start+LIMIT)
            out['diagnostic'],out['sampler']=posterior(root,c)
            out['stages']['AleRax']=stage([ale,'-f','families','-s','species','--species-tree-search','SKIP',
                '--rec-model','UndatedDTL','--gene-tree-rooting','UNIFORM','--seed',str(seed),'-g',str(DRAWS),'-p','ale'],root,start+LIMIT)
            out['history']=sample_history(root)
            out['status']='success' if out['diagnostic']['qualified'] else 'convergence-flag'
            out['ale_log']=(root/'stdout').read_text(errors='replace')
        except subprocess.TimeoutExpired:out['status']='timeout'
        except Exception as e:
            out.update(status='failed',error=repr(e))
            if (root/'stdout').exists():out['log']=(root/'stdout').read_text(errors='replace')[-1700:]
        out['wall']=time.monotonic()-start
        if out['wall']>LIMIT and out['status'] in ('success','convergence-flag'):out['status']='timeout'
        out['cpu_completed_stages']=time.thread_time()-cs+sum(v['cpu'] for v in out['stages'].values())
        out['rss_completed_stages']=max((v['rss_bytes'] for v in out['stages'].values()),default=None)
    return out

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('--mrbayes',required=True,type=Path);cli.add_argument('--alerax',required=True,type=Path)
    args=cli.parse_args()
    assert all(sha(BASE/k)==v for k,v in DIGESTS.items())
    ident=dict(inputs=DIGESTS,design=sha(HERE/'design.md'),runner=sha(Path(__file__)),mb=sha(args.mrbayes),ale=sha(args.alerax),
               tool_paths=[str(args.mrbayes.resolve()),str(args.alerax.resolve())],scorers={k:sha(HERE.parent/'generax'/k) for k in ['trees.py','event_accuracy.py']})
    key=hashlib.sha256(json.dumps(ident,sort_keys=True).encode()).hexdigest()
    cases=list(map(json.loads,gzip.open(BASE/'inputs.jsonl.gz','rt')))
    random.Random(2026111919).shuffle(cases)
    with (OUT/'lock').open('a') as lock,ThreadPoolExecutor(max_workers=8) as pool:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        protocol=OUT/'protocol.json'
        if protocol.exists():assert json.loads(protocol.read_text())==ident
        else:protocol.write_text(json.dumps(ident,indent=2)+'\n')
        for begin in range(0,len(cases),32):
            dest=OUT/f'block-{begin//32:02}.jsonl.gz'; rec=dest.with_suffix('.receipt.json')
            group=cases[begin:begin+32];want=[x['family'] for x in group]
            if dest.exists():
                assert json.loads(rec.read_text())==dict(key=key,sha256=sha(dest),families=want)
                continue
            assert not rec.exists()
            tmp=dest.with_suffix('.active')
            with gzip.open(tmp,'wt',compresslevel=3) as stream:
                for row in pool.map(lambda c:run(c,*ident['tool_paths']),group):
                    stream.write(json.dumps(row,separators=(',',':'))+'\n')
            os.replace(tmp,dest);rec.write_text(json.dumps(dict(key=key,sha256=sha(dest),families=want))+'\n')
            print('completed',begin+len(group),flush=True)
if __name__=='__main__': main()
