"""Matched primary-root comparisons on archived ordinary searches and ML fits."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import random
import tempfile
import traceback

from panel import ROOT_MODELS, inputs, invoke, records, save, sha, csv, parse, summary
from verify_native_models import midpoints
from fair_compare import host
from event_accuracy import key

ARMS=('reconciliation','joint')

def canonical(text):
    nodes,root=parse(text)
    def visit(i):
        node=nodes[i]
        label="'"+node['label'].replace("'","''")+"'"
        tree='('+','.join(sorted(visit(j) for j in node['children']))+')' if node['children'] else label
        return tree if i==root else tree+':'+format(node['length'],'.17g')
    return visit(root)+';'

class Incomplete(Exception):
    def __init__(self,status,detail):
        super().__init__(str(detail))
        self.status=status

def run(binary,args,d,stage):
    status,doc,cost=invoke(binary,args,d,stage)
    if status!='success':
        raise Incomplete(status,doc if isinstance(doc,str) else doc['search']['stop_reason'])
    return doc,cost

def parameters(d,c,f):
    args=inputs(d,c)
    (d/'tree').write_text(f['tree'])
    (d/'rates').write_text(json.dumps(f['dtl']))
    args=['evaluate',*args,'--parameter-mode','fixed','--x-rate','fixed:'+str(f['eta']),
          '--free-rate-rates',csv(f['rates']),'--free-rate-weights',csv(f['weights'])]
    if c['type']=='codon':
        args+=['--codon-frequencies',csv(f['codon']),'--omega',str(f['omega']),'--kappa',str(f['kappa'])]
    return args

def root_profile(binary,args,d,c,arm,label):
    extra=['--root-evidence',arm]
    if arm=='joint':extra+=['--root-model',ROOT_MODELS[c['type']]]
    doc,cost=run(binary,[*args,*extra,'--event-support','off','--support-draws','0','--traceback-mode','off'],d,label)
    roots=doc['root_support']['roots']
    entries={summary(parse(r['gene_tree_newick']))[3]:r for r in roots}
    assert len(entries)==len(roots)==2*len(c['mapping'])-3
    field='log_sequence_'+ROOT_MODELS[c['type']].replace('.','_').replace('-','_')
    def score(r):
        if r['log_reconciliation'] is None:return -math.inf
        return r['log_reconciliation']+(r[field] if arm=='joint' else 0.)
    peak=max(map(score,entries.values()))
    # Native traversal order breaks numerical ties identically in both arms.
    split=next(s for s,r in entries.items() if score(r)>=peak-1e-8)
    assert math.isfinite(peak) and abs(sum(r['weight'] for r in roots)-1)<1e-8
    return doc,cost,entries,split,peak

def decode(binary,args,d,c,tree,label):
    (d/'tree').write_text(canonical(tree))
    doc,cost=run(binary,[*args,'--root-support','off','--support-roots','fixed','--event-support','dtx'],d,label)
    ev=doc['outputs']['observable_event_support']
    assert ev['status']=='ok' and (ev['draws_requested'],ev['threshold'],ev['seed'])==(256,.35,0)
    calls=[key(x['feature'][1:]) for x in ev['calls'] if x['feature'][0]=='T2']
    t,p=Counter(c['truth']),Counter(calls)
    return calls,[sum((t&p).values()),sum((p-t).values()),sum((t-p).values())],cost

def compare(task):
    binary,c,f,order=task
    record={k:c[k] for k in ('family','type','condition','regime','generator','seed')}
    record.update(setup=f['status'],arms={},order=order,setup_cost=f['costs'])
    if f['status']!='success':
        record.update(detail=f.get('detail'),stage=f.get('stage'))
        return record
    actual=summary(parse(c['true_tree']))
    edges=midpoints(f['tree'])
    record['true_edge_available']=actual[3] in edges
    results={}
    for arm in order:
        a=record['arms'][arm]={'status':'success'}
        try:
            with tempfile.TemporaryDirectory() as tmp:
                d=Path(tmp)
                args=parameters(d,c,f)
                doc,cost,entries,split,peak=root_profile(binary,args,d,c,arm,arm)
                assert entries.keys()==edges.keys()
                tree=edges[split]
                truth=actual[3]==split
                a.update(profile=cost,root=int(truth),split=split,score=peak,log_sequence=doc['scores']['log_sequence'],
                         fitted_ll_gap=doc['scores']['log_sequence']-f['ll'],tree=tree,
                         rf=len(actual[2]^summary(parse(tree))[2])/(2*len(actual[2])))
                assert abs(a['fitted_ll_gap'])<1e-5, a['fitted_ll_gap']
                results[arm]=(doc['scores'],doc['reconciliation_state']['gene_tree'],
                              {s:r['log_reconciliation'] for s,r in entries.items()})
                a['calls'],a['T2'],a['decode']=decode(binary,args,d,c,tree,'decode')
        except Exception as exc:
            a.update(status=getattr(exc,'status','failed'),detail=traceback.format_exc(limit=2))
    if len(results)==2:
        assert results['reconciliation']==results['joint']
        record['identical_primary_and_per_edge_reconciliation']=True
    return record

def main():
    p=argparse.ArgumentParser()
    p.add_argument('binary',type=Path);p.add_argument('directory',type=Path)
    a=p.parse_args()
    ip=a.directory/'inputs.jsonl.gz';fp=a.directory/'fits.jsonl.gz'
    manifest=json.loads((a.directory/'fits.json').read_text())
    assert (manifest['fits'],manifest['input'])==(sha(fp),sha(ip))
    fits={(r['family'],r['type']):r for r in records(fp)}
    rows=records(ip)
    assert len(rows)==len(fits)
    rng=random.Random(198311);rng.shuffle(rows)
    tasks=[]
    for c in rows:
        order=list(ARMS);rng.shuffle(order)
        tasks.append((a.binary,c,fits[c['family'],c['type']],order))
    out=a.directory/'root-comparison.jsonl.gz'
    with ThreadPoolExecutor(4) as pool:save(out,pool.map(compare,tasks))
    (a.directory/'root-comparison.json').write_text(json.dumps(dict(host=host(),binary=sha(a.binary),inputs=sha(ip),
        fits=sha(fp),rows=sha(out),script=sha(__file__)),indent=2)+'\n')
if __name__=='__main__':main()
