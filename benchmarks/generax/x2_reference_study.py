"""Exact small-tree two-layer channel verification and posthoc mechanism test."""
import hashlib
import importlib.util
import json
import math
import subprocess
from fractions import Fraction as Q
from pathlib import Path

from trees import parse,summary
from conditions_metrics import metrics

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'benchmarks/results/x2-reference-study'
EXE=ROOT/'.validation/dtlx-identifiability/aioi_x2_reference'
OLD=ROOT/'benchmarks/results/msc-mechanism-study'
spec=importlib.util.spec_from_file_location('x1',ROOT/'reference/verify_x1_channel.py')
oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
def dump(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def rooted(t):return tuple(sorted(tuple(sorted(c)) for c in summary(parse(t))[1]))
def unrooted(t):return tuple(sorted(tuple(sorted(c)) for c in summary(parse(t))[2]))


def polynomial_basis(degree):
    grid=[Q(k,degree) for k in range(degree+1)];basis=[]
    for i,x in enumerate(grid):
        coefficients=[Q(1)]
        for j,y in enumerate(grid):
            if i==j:continue
            out=[Q(0)]*(len(coefficients)+1)
            for k,c in enumerate(coefficients):out[k]-=c*y/(x-y);out[k+1]+=c/(x-y)
            coefficients=out
        basis.append(coefficients)
    return grid,basis


def kernel(n):
    labels=tuple('abcde'[:n]);trees=oracle.trees(labels);size=len(trees);degree=n-1
    grid,basis=polynomial_basis(degree)
    samples=[{h:dict(oracle.channel(h,eta)) for h in trees} for eta in grid]
    coefficients=[]
    for h in trees:
        for g in trees:
            coefficients.append([sum(samples[i][h].get(g,Q(0))*basis[i][k] for i in range(degree+1)) for k in range(degree+1)])
    def matrix(eta):return [[sum(c*eta**k for k,c in enumerate(coefficients[i*size+j])) for j in range(size)] for i in range(size)]
    checks=[]
    for eta in [Q(0),Q(1,4),Q(2,3),Q(1)]:
        K=matrix(eta)
        for i,h in enumerate(trees):
            assert sum(K[i])==1 and all(p>=0 for p in K[i])
            exact=dict(oracle.channel(h,eta));assert all(K[i][j]==exact.get(g,Q(0)) for j,g in enumerate(trees))
        # Exact row-mass conservation of K^2, without cubic matrix multiplication.
        assert all(sum(K[i][j]*sum(K[j]) for j in range(size))==1 for i in range(size))
        if eta==0:assert all(K[i][j]==int(i==j) for i in range(size) for j in range(size))
        checks.append(dict(eta=str(eta),exact_X1_and_X2_row_normalization=True))
    path=BASE/f'kernel-{n}.tsv'
    path.write_text(f'{size}\t{degree}\n'+''.join('\t'.join(format(float(c),'.17g') for c in row)+'\n' for row in coefficients))
    return trees,path,dict(leaves=n,rooted_topologies=size,degree=degree,exact_checks=checks)


assert not (BASE/'protocol.json').exists(),'Preserve completed X2 research.'
BASE.mkdir(parents=True,exist_ok=True)
dump(BASE/'protocol.json',dict(posthoc=True,new_heldout_claim=False,
    kernel='K2_eta(G|H)=sum_J K1_eta(J|H) K1_eta(G|J); shared eta in both layers.',
    model_scope='Exact enumeration, 3..5 leaves only; no installed CLI model; no production-scale inverse recurrence.',
    likelihood='Actual native DTL summed histories followed by two normalized channels; ascertainment exactly once.',
    fit='Free D/T/L [0,20], eta [0,1], multistart bounded local fit. DTL boundary retained; X1 is not nested.',
    diagnostic_cohort='All 48 prior MSC genealogies; three U/all roots; known prior outcomes, no new superiority claim.',
    source_sha256={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),ROOT/'benchmarks/x2_reference.cpp']},
    executable_sha256=hashlib.sha256(EXE.read_bytes()).hexdigest()))
algebra=[];native=[]
for n in [3,4,5]:
    trees,path,proof=kernel(n);algebra.append(proof)
    shared=OLD/'strata/balanced-t0.5';mapping=BASE/f'mapping-{n}.tsv'
    species={g:g.upper() if g!='e' else 'A' for g in 'abcde'[:n]}
    mapping.write_text('gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in species.items()))
    candidates=BASE/f'verify-{n}.tsv';candidates.write_text(''.join(f'R{i}\t{oracle.key(t)};\t.1\t.1\t.2\t0\n' for i,t in enumerate(trees)))
    command=[str(EXE),'verify',str(shared/'species.nwk'),str(mapping),str(path),str(candidates)]
    result=subprocess.run(command,capture_output=True,text=True,timeout=120);assert result.returncode==0,result.stderr
    native.append(dict(command=command,result=json.loads(result.stdout)))
dump(BASE/'verification.json',dict(status='passed',exact_algebra=algebra,native_inverse_X1_checks=native))

for shared in sorted((OLD/'strata').iterdir()):
    folder=BASE/shared.name;folder.mkdir()
    rooted_trees=dict(line.split('\t',1) for line in (shared/'rooted.tsv').read_text().splitlines())
    all_profiles=[r for line in (shared/'profiles.jsonl').read_text().splitlines() for r in json.loads(line)['roots']]
    seeds=folder/'seeds.tsv'
    lines=[]
    for id,tree in rooted_trees.items():
        record=next(r for r in all_profiles if rooted(r['tree'])==rooted(tree));p=record['profiles']['DTL'];eta=record['profiles']['DTLX']['eta']
        lines.append(f'{id}\t{tree}\t{p["D"]:.17g}\t{p["T"]:.17g}\t{p["L"]:.17g}\t{eta:.17g}\n')
    seeds.write_text(''.join(lines))
    command=[str(EXE),'profile',str(shared/'species.nwk'),str(shared/'mapping.tsv'),str(BASE/'kernel-4.tsv'),str(seeds)]
    result=subprocess.run(command,capture_output=True,text=True,timeout=180);assert result.returncode==0,result.stderr
    (folder/'profiles.jsonl').write_text(result.stdout);dump(folder/'command.json',command)
    print('profiled',shared.name,flush=True)

output=[]
for d in json.loads((OLD/'datasets.json').read_text()):
    if d['start']!='NJ':continue
    shared=OLD/'strata'/d['stratum'];folder=BASE/d['stratum']
    profiles=[json.loads(line) for line in (folder/'profiles.jsonl').read_text().splitlines()]
    branches=[json.loads(line) for line in (Path(d['directory'])/f'branches-{d["sites"]}.jsonl').read_text().splitlines()]
    candidates=[]
    for b in branches:
        winner=max([p for p in profiles if unrooted(p['tree'])==unrooted(b['tree'])],key=lambda p:p['log_reconciliation'])
        candidates.append(dict(id=b['id'],tree=b['tree'],objective=b['log_sequence']+winner['log_reconciliation'],parameters=winner))
    winner=max(candidates,key=lambda c:c['objective'])
    output.append(dict(dataset=d['id'],family=d['family'],sites=d['sites'],stratum=d['stratum'],method='experimental_X2',
        metrics=metrics(parse(Path(d['truth']).read_text()),parse(winner['tree'])),candidates=candidates,winner=winner['id']))
dump(BASE/'results.json',output)
baseline=json.loads((OLD/'diagnostics.json').read_text())
report={}
for n in [100,500]:
    a={r['family']:r for r in output if r['sites']==n}
    x={r['family']:r for r in baseline if r['sites']==n and r['method']=='exhaustive_DTLX'}
    seq={r['family']:r for r in baseline if r['sites']==n and r['method']=='sequence_only'}
    delta=[a[f]['metrics']['unrooted_rf_normalized']-x[f]['metrics']['unrooted_rf_normalized'] for f in sorted(a)]
    report[str(n)]=dict(families=48,mean_X2_RF=sum(r['metrics']['unrooted_rf_normalized'] for r in a.values())/48,
        mean_X1_RF=sum(r['metrics']['unrooted_rf_normalized'] for r in x.values())/48,
        mean_sequence_RF=sum(r['metrics']['unrooted_rf_normalized'] for r in seq.values())/48,
        X2_vs_X1=dict(wins=sum(v<0 for v in delta),ties=sum(v==0 for v in delta),losses=sum(v>0 for v in delta)))
dump(BASE/'analysis.json',dict(posthoc=True,new_accuracy_claim=False,results=report))
dump(BASE/'input-sha256.json',{str(p.relative_to(BASE)):hashlib.sha256(p.read_bytes()).hexdigest() for p in BASE.rglob('*') if p.is_file() and p.name!='input-sha256.json'})
print(json.dumps(report,indent=2))
