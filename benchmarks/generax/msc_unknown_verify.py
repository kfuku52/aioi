"""No-truth input invariance and independent dense finite-prior checks."""
import json,math,subprocess
from pathlib import Path
from msc_unknown_study import ROOT,BASE,UNKNOWN,frozen
from msc_search_study import dump
from coalescent_verify import raw,node
from trees import parse

frozen();rows=json.loads((BASE/'results.json').read_text());assert len(rows)==960
assert all(r['status'] in ['success','partial'] for r in rows)
for r in rows:
    rec=r['record'];assert rec['evaluations']<=200000
    assert r['exit_code']==(6 if rec['partial'] else 0)
    assert abs(rec['objective']-rec['log_sequence']-rec['log_reconciliation'])<1e-8
    assert abs(rec['objective']-rec['trace'][-1])<1e-7
    assert all(b>=a-1e-8 for a,b in zip(rec['trace'],rec['trace'][1:]))
    if r['method'].startswith('unknown'):
        assert not rec['input_species_lengths_used'] and not rec['known_coalescent_parameters']
        assert abs(sum(w['weight'] for w in rec['conditional_root_weights'])-1)<1e-10
output=BASE/'verification';output.mkdir(exist_ok=True);maximum=0.;checks=0
for r in rows:
    if not r['method'].startswith('unknown') or r['sites']!=100 or r['start']!='NJ' or r['interval']!=.05 or not r['family'].endswith('-0'):continue
    sn,sr=parse((ROOT/r['directory']/'species.nwk').read_text());order=[]
    def visit(i):
        for c in sn[i]['children']:visit(c)
        order.append(i)
    visit(sr);mean=float(r['method'].removeprefix('unknown'));populations=[]
    for sample in range(1,17):
        pop=[node(n['children'],[n['label'].lower()] if not n['children'] else []) for n in sn];dimension=0
        for i in order:
            if i!=sr and sn[i]['children']:
                base=[2,3,5,7,11,13][dimension];index=sample;weight=1;u=0
                while index:weight/=base;u+=weight*(index%base);index//=base
                pop[i]['length']=-mean*math.log1p(-u);dimension+=1
        populations.append((pop,sr))
    for root in r['record']['conditional_root_weights']:
        expected=sum(raw(pop,root['tree']) for pop in populations)/16
        error=abs(math.log(expected)-root['log_probability']);assert error<1e-8,(r['id'],r['method'],error)
        maximum=max(maximum,error);checks+=1
first=next(r for r in rows if r['species']==4 and r['method']=='unknown1' and r['status']=='success')
data=ROOT/first['directory'];prefix=output/'length-invariance'
cmd=[str(UNKNOWN),'infer',str(data/'species.nwk'),str(data/'mapping.tsv'),str(data/f'n{first["sites"]}.fasta'),str(data/f'n{first["sites"]}.{first["start"]}.nwk'),'topology-prior','1',str(prefix),'200000','30']
if not Path(str(prefix)+'.run.json').exists():
    result=subprocess.run(cmd,capture_output=True,text=True,timeout=60);assert result.returncode==0,result.stderr
same=json.loads(Path(str(prefix)+'.run.json').read_text());assert abs(same['objective']-first['record']['objective'])<1e-10
assert same['conditional_root_weights']==first['record']['conditional_root_weights']
record=dict(status='passed',outputs=960,objective_budget_traces_verified=True,dense_prior_root_checks=checks,
    maximum_dense_log_error=maximum,true_length_removal_invariance=True,scope='Finite 16-point prior; not demographic inference.')
dump(ROOT/'docs/validation/msc-unknown-verification.json',record);print(json.dumps(record,indent=2))
