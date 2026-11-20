"""Test fixed-state loss interventions with no changes to the inference executable."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
from event_accuracy import native_events
OUT = ROOT/'docs/validation/loss-validation-20261119'
BASE = ROOT/'docs/validation/manuscript-confirmation-20261119'
OLD = ROOT/'docs/validation/manuscript-length-20261119'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def lines(p):
    with gzip.open(p,'rt') as f:
        yield from map(json.loads, f)


def run(probe, request):
    result = subprocess.run([probe],input=json.dumps(request)+'\n',capture_output=True,text=True,timeout=180,check=True)
    return json.loads(result.stdout)


def triple(truth, calls):
    a,b=Counter(truth),Counter(calls)
    return [sum((a & b).values()),sum((b-a).values()),sum((a-b).values())]


def records(cohort):
    base=OLD if cohort=='development' else BASE
    inp=base/('inputs.json.gz' if base==OLD else 'inputs.jsonl.gz')
    assert sha(inp)==json.loads((base/'protocol.json').read_text())['input_sha256']
    if base==OLD:
        with gzip.open(inp,'rt') as f: cases={r['family']:r for r in json.load(f) if r['length']==1000}
        files=[OLD/'results.jsonl.gz']
    else:
        cases={r['family']:r for r in lines(inp) if r['panel']=='main'}
        files=sorted(BASE.glob('fits-*.jsonl.gz'));assert len(files)==40
    seen=set()
    for path in files:
        if base==BASE:
            receipt=json.loads(path.with_suffix('.receipt.json').read_text())
            assert sha(path)==receipt['digest']
        for row in lines(path):
            f=row['family']
            if f not in cases or row.get('length',1000)!=1000 or row['method']!='aioi_DTLX':continue
            assert f not in seen and row['status']=='success';seen.add(f)
            c=cases[f];raw=row['raw']['run'] if base==OLD else row['raw']
            pre=native_events(raw['outputs']['reconciliation_document'])
            if base==BASE:
                assert pre==row['pred']
            yield c, raw['reconciliation_state'], pre
    assert seen==set(cases) and len(seen)==(120 if base==OLD else 1200)


def process(probe, cohort, item, audit=False):
    c,state,pred=item
    f=c['family']
    seed=int.from_bytes(hashlib.sha256((cohort+f).encode()).digest()[:4],'big')
    draws=1024 if audit else 256
    request=dict(state=state, draws=draws, seed=seed+(3098597 if audit else 0))
    if not audit and cohort=='confirmation' and c['generator']=='undated_forward' and 'D' in c['regime']:
        request['oracle']=c['history']['rates']['loss']
        assert request['oracle']==.35
    result=dict(family=f,generator=c['generator'],regime=c['regime'],draws=draws,oracle_planned='oracle' in request)
    try:
        a=run(probe,request)
        # The fixed fitted d/t can be supercritical at oracle l. Its infeasibility
        # has no bearing on sampling the original fitted model in the other arm.
        if 'oracle' in request and 'subcritical' in a.get('error',''):
            result['oracle_status']='inadmissible'
            result['oracle_reason']=a['error']
            a=run(probe,{k:v for k,v in request.items() if k!='oracle'})
        if 'error' in a:raise ValueError(a['error'])
        for k,j in [('L','Lobs'),('T2','T2')]:
            if Counter(a['baseline'][k])!=Counter(pred[j]):raise ValueError('baseline signature mismatch: '+k)
        truth=c['truth'];base=a['baseline']
        result.update(status='success',loss=state['loss'],truth_L=truth['Lobs'],base_L=base['L'],
                      votes=a['votes'],base_T2=triple(truth['T2'],base['T2']))
        if 'oracle' in a:
            result.update(oracle_status='success',oracle_L=triple(truth['Lobs'],a['oracle']['L']),
                          oracle_T2=triple(truth['T2'],a['oracle']['T2']))
    except (ValueError,RuntimeError,subprocess.SubprocessError) as ex:
        result.update(status='failed',error=str(ex))
    return result


def marginal(row,threshold):
    return [key for key,levels in row['votes'].items() for n in levels if n/row.get('draws',256)>=threshold]


def score(rows,threshold):
    sums=[0,0,0]
    for r in rows:
        calls=r['base_L'] if threshold is None else marginal(r,threshold)
        for j,x in enumerate(triple(r['truth_L'],calls)):sums[j]+=x
    tp,fp,fn=sums
    return dict(counts=sums,precision=tp/(tp+fp) if tp+fp else 0,recall=tp/(tp+fn))


def main(probe):
    OUT.mkdir(exist_ok=True,parents=True)
    case=dict(species_tree='(A,B);',gene_tree='g;',detection={'A':1,'B':1},mapping={'g':'A'},
              duplication=0,transfer=0,loss=.5,eta=0,origin='uniform',ascertainment=True)
    q=run(probe,dict(state=case,seed=3781,draws=8192))
    estimate=q['votes']['[["g"],["B"]]'][0]/8192
    assert abs(estimate-2/11)<.02 and not q['baseline']['L']
    for cohort in ('development','confirmation'):
        data=list(records(cohort))
        with ThreadPoolExecutor(6) as pool:
            rows=list(pool.map(lambda item:process(probe,cohort,item),data))
        with gzip.open(OUT/(cohort+'.jsonl.gz'),'wt') as out:
            for row in rows:out.write(json.dumps(row,separators=(',',':'))+'\n')
        status=Counter(r['status'] for r in rows)
        print(cohort,status,flush=True)
        if len(status)!=1 or 'success' not in status:
            raise RuntimeError(str([r for r in rows if r['status']!='success'][:2]))
        if cohort=='development':
            baseline=score(rows,None)
            grid=[dict(threshold=i/20,**score(rows,i/20)) for i in range(1,20)]
            eligible=[v for v in grid if v['precision']>=baseline['precision']]
            chosen=max(eligible,key=lambda v:(v['recall'],v['threshold']))['threshold'] if eligible else None
            (OUT/'threshold.json').write_text(json.dumps(dict(threshold=chosen,baseline=baseline,grid=grid,
                analytic_probability=2/11, sampled_probability=estimate,probe_sha256=sha(Path(probe)),
                design_sha256=sha(HERE/'design.md')),indent=2)+'\n')
            print('locked threshold',chosen,flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('probe');parser.add_argument('--audit',action='store_true')
    args=parser.parse_args()
    if args.audit:
        assert (OUT/'threshold.json').is_file()
        with ThreadPoolExecutor(6) as pool, gzip.open(OUT/'confirmation-audit.jsonl.gz','wt') as out:
            for row in pool.map(lambda item:process(args.probe,'confirmation',item,True),records('confirmation')):
                out.write(json.dumps(row,separators=(',',':'))+'\n')
    else:main(args.probe)

