"""Cross-binary, paired accuracy and timing confirmation of the automatic mode."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import math
import traceback
import random
from statistics import median
from tempfile import TemporaryDirectory
from panel import HERE, OUT, ROOT, gzip, json, Path, sys
from compare import command, engine, host, key, lines, measure, parse, sha, summary, triple

def inputs(folder, c):
    paths={k:str(folder/k) for k in ('initial','species','alignment','mapping')}
    for k in ('initial','species'):
        Path(paths[k]).write_text(c[k])
    Path(paths['alignment']).write_text(c['fasta'])
    Path(paths['mapping']).write_text('gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in sorted(c['mapping'].items())))
    return paths

def infer(folder, paths, exe, cfg):
    args=command(dict(paths=paths,model='JC'),'aioi_DTLX',dict(path=str(exe)),cfg,folder)
    args[args.index('--root-support')+1]='conditional'
    args+=['--event-support','dtx']
    cost=measure(args,folder/'stdout',folder/'stderr')
    record=json.loads((folder/'aioi.run.json').read_text())
    assert record['status']=='success'
    return record,cost

def evaluate(folder, paths, exe, state, evidence):
    args=[str(exe),'evaluate','--alignment',paths['alignment'],'--mapping',paths['mapping'],
          '--species-tree',paths['species'],'--gene-tree',str(folder/'fit'),'--model','JC','--datatype','dna',
          '--parameter-mode','fixed','--reconciliation','DTLX','--dtl-parameters',str(folder/'rates'),
          '--x-rate','fixed:'+str(state['eta']),'--origin',state['origin'],
          '--ascertainment','at-least-one' if state['ascertainment'] else 'none','--event-support','dtx']
    if evidence:args+=['--root-evidence',evidence]
    cost=measure(args,folder/'stdout',folder/'stderr')
    doc=json.loads((folder/'stdout').read_text())
    assert doc['status']=='success'
    return doc,cost

def identity(doc):
    representative=dict(doc['outputs']['representative_reconciliation'])
    provenance=dict(representative['provenance'])
    assert provenance.pop('software_version')==doc['software_version']
    representative['provenance']=provenance
    return [doc['scores'],doc['reconciliation_state'],doc['outputs']['gene_tree_newick'],
            representative,doc['search']['evaluations']]

def events(doc):
    out=doc['outputs']
    return [out[k] for k in ('observable_event_support','observable_loss_support')]

def by_edge(doc):
    return {e['gene_tree_newick']:e for e in doc['root_support']['roots']}

def endpoint(doc, truth_root, truth_t):
    edges=by_edge(doc)
    best=max(e['weight'] for e in edges.values())
    winners=[k for k,e in edges.items() if e['weight']>=best*math.exp(-1e-9)]
    correctness=sum(summary(parse(k))[3]==truth_root for k in winners)/len(winners)
    report=doc['outputs']['observable_event_support']
    calls=[key(c['feature'][1:]) for c in report['calls'] if c['feature'][0]=='T2']
    return dict(root=correctness,T2=triple(truth_t,calls))

def case_run(item,previous,binary,cfg):
    idx,c,timed=item
    row={k:c[k] for k in ('family','condition','generator','regime')}
    row.update(status='missing',timed=timed,truth_T2=len(c['truth_T2']))
    try:
        with TemporaryDirectory(prefix='aioi-circ037-') as tmp:
            folder=Path(tmp); paths=inputs(folder,c)
            order=['old','new'] if idx%2 else ['new','old']
            fits={};costs={}
            for arm in (order if timed else ['new']):
                dest=folder/arm;dest.mkdir()
                fits[arm],costs[arm]=infer(dest,paths,previous if arm=='old' else binary,cfg)
            if timed:
                assert identity(fits['old'])==identity(fits['new'])
                assert events(fits['old'])==events(fits['new'])
                row['ordinary']=costs
            new=fits['new'];st=new['reconciliation_state']
            (folder/'fit').write_text(st['gene_tree'])
            (folder/'rates').write_text(json.dumps({k:st[k] for k in ('duplication','transfer','loss')}))
            rec,_=evaluate(folder,paths,previous,st,'reconciliation')
            auto,_=evaluate(folder,paths,binary,st,None)
            assert events(auto)==events(rec)==events(new)
            rec_edges=by_edge(rec)
            auto_edges=by_edge(auto)
            pair_costs={'old':[],'new':[]}
            explicit={}
            for arm in (order+order[::-1] if timed else order):
                doc,cost=evaluate(folder,paths,previous if arm=='old' else binary,st,'joint')
                pair_costs[arm].append(cost)
                if arm in explicit:assert doc['root_support']==explicit[arm]['root_support']
                explicit[arm]=doc
            if timed:row['reporting']=pair_costs
            assert events(explicit['old'])==events(explicit['new'])
            old_joint,new_joint=map(by_edge,(explicit['old'],explicit['new']))
            assert len(old_joint)==2*len(c['mapping'])-3
            assert rec_edges.keys()==auto_edges.keys()==old_joint.keys()==new_joint.keys()
            diff=0.;weight_diff=0.
            for k,a in auto_edges.items():
                assert a['weight']==new_joint[k]['weight']
                assert a['event_sampling_weight']==rec_edges[k]['weight']
                diff=max(diff,abs(a['log_sequence_circulation']-old_joint[k]['log_sequence_circulation']))
                weight_diff=max(weight_diff,abs(a['weight']-old_joint[k]['weight']))
            assert diff<1e-7 and weight_diff<1e-8, (diff,weight_diff)
            root=summary(parse(c['truth_root']))[3]
            for arm,doc in [('auto',auto),('reconciliation',rec),('joint',explicit['new'])]:
                row[arm]=endpoint(doc,root,c['truth_T2'])
            row.update(max_abs_log_error=diff,max_abs_weight_error=weight_diff,status='success')
    except (AssertionError,ValueError,RuntimeError,KeyError,TimeoutError) as e:
        row.update(status='timeout' if isinstance(e,TimeoutError) else 'partial' if 'exit 6:' in str(e) else 'failed',error=traceback.format_exc(limit=2))
    return row

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('previous',type=Path);ap.add_argument('binary',type=Path)
    ap.add_argument('--smoke',action='store_true');args=ap.parse_args()
    cfg=json.loads((ROOT/'docs/validation/native-event-support-20261120/protocol.json').read_text())['cfg']
    assert sha(args.previous)==json.loads((ROOT/'docs/validation/nonreversible-roots-20261120/run.json').read_text())['binary']['executable_sha256']
    cases=list(lines(OUT/'inputs.jsonl.gz'));assert len(cases)==432
    seen=set();entries=[];timed_index=0
    for case in cases:
        cell=tuple(case[k] for k in ('condition','generator','regime'))
        timed=cell not in seen
        if timed:timed_index+=1
        entries.append((timed_index if timed else len(entries),case,timed));seen.add(cell)
    assert len(seen)==48
    random.Random(370104).shuffle(entries)
    first=case_run(next(x for x in entries if x[2]),args.previous,args.binary,cfg)
    if first['status']!='success': raise RuntimeError(first)
    if args.smoke: print(first);sys.exit()
    with ThreadPoolExecutor(6) as pool:
        rows=list(pool.map(lambda x:case_run(x,args.previous,args.binary,cfg),entries))
    with gzip.open(OUT/'families.jsonl.gz','wt') as f:
        for r in rows:f.write(json.dumps(r)+'\n')
    report=dict(binaries=list(map(engine,[args.previous,args.binary])),host=host(),workers=6,
        statuses=dict(Counter(r['status'] for r in rows)),sha256={p.name:sha(p) for p in
          (HERE/'design.md',HERE/'panel.py',HERE/'confirm.py',OUT/'inputs.jsonl.gz',OUT/'families.jsonl.gz')})
    (OUT/'run.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report['statuses'])
