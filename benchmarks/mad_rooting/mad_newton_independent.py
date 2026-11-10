"""Seal and run the independent MAD branch optimizer comparison."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import sqlite3
import subprocess
import tempfile
import traceback

from common import cpu_name
from mad_rooting_study import THREADS, assign_lengths, capture, engine, forward, init_db, newick, score, truth_events
from common import command
from common import execute
from common import dump, sha
from trees import nj_start, parse, summary

import numpy as np
import scipy
from scipy.linalg import expm
from scipy.special import gammainc, gammaincinv


HERE = Path(__file__).resolve().parent
DESIGN = HERE/'mad-newton-independent-v1.json'
EMPIRICAL = HERE.parents[1]/'include/aioi/detail/empirical_aa.hpp'
METHODS = ('brent','newton')


def species_tree(size, asymmetric, rng):
    labels = [f'S{i}' for i in rng.permutation(size)]

    def make(names):
        if len(names)==1:
            return names[0], 0.
        split = max(1,len(names)//(3 if asymmetric else 2))
        left, a = make(names[:split])
        right, b = make(names[split:])
        height = max(a,b)+.04
        return f'({left}:{height-a:.8g},{right}:{height-b:.8g})', height

    return make(labels)[0]+';'


def kernel(model, shape):
    if model=='WAG+G4':
        text = EMPIRICAL.read_text()
        freq, exchanges = [np.fromstring(re.search(r'wag_'+name+r'\{([^}]+)\}',text)[1].strip().rstrip(','),sep=',')
                           for name in ('frequencies','exchangeabilities')]
        alphabet = 'ARNDCQEGHILKMFPSTWYV'
    else:
        alphabet = 'ACGT'
        freq = np.array([.25]*4 if model=='JC' else [.34,.16,.21,.29])
        exchanges = np.array([1.]*6 if model=='JC' else [1.,3.8,.65,1.4,4.7,1.])
    n = len(alphabet)
    i,j = np.triu_indices(n,1)
    assert len(freq)==n and len(exchanges)==len(i) and np.isclose(freq.sum(),1)
    matrix = np.zeros((n,n))
    matrix[i,j],matrix[j,i] = exchanges*freq[j],exchanges*freq[i]
    np.fill_diagonal(matrix,-matrix.sum(axis=1))
    matrix /= -np.dot(freq,matrix.diagonal())
    rates = [1.] if model=='JC' else 4*np.diff([0.,*gammainc(shape+1,gammaincinv(shape,np.arange(1,4)/4)),1.])
    assert np.isclose(np.mean(rates),1.) and np.allclose(freq@matrix,0.)
    return np.array(list(alphabet)),freq,matrix,rates


def simulate_alignment(tree, model_kernel, sites, rng):
    alphabet,freq,matrix,rates = model_kernel
    category = rng.integers(len(rates),size=sites)
    partitions = [np.flatnonzero(category==k) for k in range(len(rates))]
    sequences = {}

    def visit(node, states):
        if not node['children']:
            sequences[node['label']] = ''.join(alphabet[states])
            return
        for child in node['children']:
            current = np.empty(sites,dtype=int)
            for rate,ix in zip(rates,partitions):
                probabilities = expm(matrix*(rate*child['length']))
                assert probabilities.min()>=-1e-12 and np.allclose(probabilities.sum(axis=1),1.)
                probabilities = probabilities.clip(min=0.)
                cdf = np.cumsum(probabilities/probabilities.sum(axis=1,keepdims=True),axis=1)
                current[ix] = (rng.random(len(ix))[:,None]>=cdf[states[ix],:-1]).sum(axis=1)
            visit(child,current)

    visit(tree,rng.choice(len(alphabet),size=sites,p=freq))
    return sequences


def seal(work, binary):
    work.mkdir(parents=True,exist_ok=False)
    plan = json.loads(DESIGN.read_bytes())
    primary, sim = plan['primary'], plan['simulation']
    definitions = [(phase,model,size,rep)
                   for phase in ('pilot','primary')
                   for rep in range(plan[phase]['families_per_cell'])
                   for size in primary['bins'] for model in primary['models']]
    large = plan['fallback'] | {'id':'fallback'}
    definitions += [('fallback',model,large,rep) for rep in range(large['families_per_model']) for model in primary['models']]
    kernels = {model:kernel(model,sim['gamma_shape']) for model in primary['models']}
    path = work/'cohort.sqlite3'
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE families(id TEXT PRIMARY KEY, phase TEXT, input_json TEXT, truth_json TEXT)')
        for index,(phase,model,size,rep) in enumerate(definitions):
            family = f'{phase}-{index:03d}'
            seed = plan['seed']+1000*index
            species = species_tree(size['species'],rep%4>=2,np.random.default_rng(seed+1))
            low,high = size['genes']
            rng = np.random.default_rng(seed+2)
            for attempt in range(10000):
                tree,events,mapping,origin = forward(species,sim['rates'],rng)
                if low<=len(mapping)<=high and 2*len(set(mapping.values()))>=size['species']:
                    break
            else:
                raise RuntimeError(f'Sealed admission exhausted for {family}')
            variable = rep%2==1
            cv = assign_lengths(tree,variable,np.random.default_rng(seed+301),sim)
            seq = simulate_alignment(tree,kernels[model],sim['sites'],np.random.default_rng(seed+701))
            datatype = 'aa' if model.startswith('WAG') else 'dna'
            initial = nj_start(seq,seed+991,20 if datatype=='aa' else 4)
            inputs = dict(species_tree=species,initial=initial,mapping=mapping,model=model,datatype=datatype,
                          alignment=''.join(f'>{g}\n{s}\n' for g,s in sorted(seq.items())))
            expected = truth_events(species,{'events':events},[])
            true_tree = newick(tree)
            assert summary(parse(true_tree))[0] == summary(parse(initial))[0] == set(mapping)
            clock = 'variable' if variable else 'clock'
            truth = dict(tree=true_tree,T2=expected['T2'],events=events,origin=origin,seed=seed,attempts=attempt+1,
                         size=size['id'],model=model,clock=clock,stratum=f"{size['id']}:{model}:{clock}",
                         genes=len(mapping),species=size['species'],true_root_tip_cv=cv)
            db.execute('INSERT INTO families VALUES(?,?,?,?)',(family,phase,json.dumps(inputs),json.dumps(truth)))
        assert db.execute('PRAGMA integrity_check').fetchone() == ('ok',)
    sources = [Path(__file__).resolve(), DESIGN, EMPIRICAL, *(HERE/f for f in (
        'mad_rooting_study.py','common.py','trees.py','events.py','metrics.py')),
        HERE.parent/'generax/event_confidence_study.py']
    explicit_brent = '--mad-branch-brent' in subprocess.check_output([str(binary),'--help'],text=True)
    dump(work/'manifest.json',dict(plan=plan,binary=engine(binary),cohort_sha256=sha(path),
        sources={str(f):sha(f) for f in sources},host=platform.platform(),
        cpu=cpu_name(),explicit_brent=explicit_brent,
        prepared_at=datetime.now(timezone.utc).isoformat(),numpy=np.__version__,scipy=scipy.__version__,threads=THREADS))
    print(json.dumps(dict(families=len(definitions),sha256=sha(path))),flush=True)


def fit(inputs, truth, binary, method, phase, root, limits, explicit_brent):
    inp,out = root/'inputs',root/'output'
    inp.mkdir()
    texts = {'species.nwk':inputs['species_tree'],'initial.nwk':inputs['initial'],
             'alignment.fasta':inputs['alignment'],'mapping.json':json.dumps(inputs['mapping']),
             'mapping.tsv':'gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in sorted(inputs['mapping'].items()))}
    for filename,value in texts.items():
        (inp/filename).write_text(value)
    argv = command('aioi_DTL',binary,inp,out,model=inputs['model'],datatype=inputs['datatype'])
    for flag,value in (('--topology-moves','nni'),('--spr-radius',0),('--candidate-refinements',0 if phase=='fallback' else 4),
                       ('--max-rounds',1 if phase=='fallback' else limits['max_rounds'])):
        argv[argv.index(flag)+1] = str(value)
    argv += ['--mad-rooting','--sequence-seed','off']
    if method=='newton':
        argv.append('--mad-branch-newton')
    elif explicit_brent:
        argv.append('--mad-branch-brent')
    if phase=='fallback':
        argv += ['--profile-timing',str(out/'timing.json')]
    measurement = execute(argv,root,limits['wall_seconds'],env=dict(os.environ,**THREADS))
    code = measurement['exit_code']
    status = 'timeout' if measurement['timed_out'] else {0:'success',6:'partial'}.get(code,'failed')
    if measurement['peak_RSS_bytes']>limits['rss_postcheck_bytes']:
        status = 'memory-budget-exceeded'
    result = dict(status=status,measurement=measurement,input_sha256={name:sha(inp/name) for name in texts})
    if status in ('success','partial'):
        try:
            result['science'] = score(out,'aioi_DTL',True,inputs,truth,substitution=inputs['model'])
            if phase=='fallback':
                result['counters'] = json.loads((out/'timing.json').read_bytes())['counters']
        except Exception:
            result.update(status='validation-failed',error=traceback.format_exc())
            result.pop('science',None)
    return result


def run(work, phase):
    manifest = json.loads((work/'manifest.json').read_bytes())
    plan = manifest['plan']
    binary = Path(manifest['binary']['path'])
    assert engine(binary)==manifest['binary'] and all(sha(f)==h for f,h in manifest['sources'].items())
    cohort = work/'cohort.sqlite3'
    assert sha(cohort)==manifest['cohort_sha256']
    with sqlite3.connect(cohort) as db:
        rows = db.execute('SELECT id,input_json,truth_json FROM families WHERE phase=? ORDER BY id',(phase,)).fetchall()
    output = work/f'{phase}.sqlite3'
    db = init_db(output)
    counts = Counter()
    for i,(family,in_json,truth_json) in enumerate(rows):
        inputs,truth = json.loads(in_json),json.loads(truth_json)
        for rep in range(plan[phase]['repetitions']):
            order = METHODS if (i+rep)%2==0 else METHODS[::-1]
            for method in order:
                with tempfile.TemporaryDirectory(prefix='aioi-mad-independent-') as tmp:
                    root = Path(tmp)
                    record = fit(inputs,truth,binary,method,phase,root,plan['limits'],manifest['explicit_brent'])
                    record.update(family=family,condition=method,repetition=rep)
                    key = f'{method}:{rep}'
                    capture(db,family,key,root)
                    db.execute('INSERT INTO results VALUES(?,?,?)',(family,key,json.dumps(record)))
                    db.commit()
                    counts[record['status']] += 1
                    if record['status']!='success':
                        print(json.dumps({k:record[k] for k in ('family','condition','repetition','status','error') if k in record}),flush=True)
        if i%6==0 or i+1==len(rows):
            print(json.dumps(dict(phase=phase,families_complete=i+1,statuses=counts)),flush=True)
    assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
    db.close()
    assert engine(binary)==manifest['binary'] and sha(cohort)==manifest['cohort_sha256']
    dump(work/f'{phase}-status.json',dict(sha256=sha(output),statuses=counts))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('phase',choices=['seal','pilot','primary','fallback'])
    parser.add_argument('--work',type=Path,required=True)
    parser.add_argument('--aioi',type=Path)
    args = parser.parse_args()
    if args.phase=='seal':
        assert args.aioi
        seal(args.work,args.aioi)
    else:
        run(args.work,args.phase)
