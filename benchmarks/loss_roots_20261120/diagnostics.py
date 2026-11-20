from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib,random,sys
from common import *
from histories import records
from dtlx_generate import nested,newick
from readout import comparison

def tag_counts(events,pred):
    types=defaultdict(list)
    for sig,kind,_ in events: types[sig].append(kind)
    counts=Counter(pred)
    total=Counter();hits=Counter()
    for sig,labels in types.items():
        kind=labels[0] if len(set(labels))==1 else 'mixed'
        total[kind]+=len(labels);hits[kind]+=min(len(labels),counts[sig])
    return dict(total=dict(total),hits=dict(hits))

def mechanism(exe,c,st):
    events=labeled(c,set(c['mapping']))
    assert Counter(s for s,k,e in events)==Counter(c['truth']['Lobs'])
    if not any(k=='T' for s,k,e in events):return
    row=dict(family=c['family'],regime=c['regime'],generator=c['generator'])
    with TemporaryDirectory() as t:
        for arm in ('returned','true_tree','plus_origin'):
            state=st if arm=='returned' else dict(st,gene_tree=c['true_tree'])
            mode='known_origin' if arm=='plus_origin' else 'fixed'
            origin=species_clades(c['species'])[c['history']['origin']]
            r,cost=probe(exe,Path(t),state,mode,origin_clade=origin)
            row[arm]=dict(status=r['status'],cost=cost)
            if r['status']=='ok':
                pred=boundaries(r['report' if mode=='known_origin' else 'fixed'])
                row[arm].update(tag_counts(events,pred))
    return row

def prune(node,keep):
    if not node['children']:return node if node['label'] in keep else None
    children=[p for child in node['children'] if (p:=prune(child,keep)) is not None]
    if not children:return None
    if len(children)==1:
        children[0]['length']+=node['length']
        return children[0]
    return dict(node,children=children)

def masked(exe,c,st):
    seed=int.from_bytes(hashlib.sha256(('mask20'+c['family']).encode()).digest()[:8],'big')
    rng=random.Random(seed)
    keep={gene for gene in sorted(c['mapping']) if rng.random()<.8}
    row=dict(family=c['family'],generator=c['generator'],regime=c['regime'],n_kept=len(keep),n_original=len(c['mapping']))
    if not keep:return dict(row,status='no_observations')
    state=dict(st,**c['history']['rates'],eta=c['history']['eta'],gene_tree=newick(prune(nested(c['true_tree']),keep)),
               mapping={g:c['mapping'][g] for g in keep},detection={k:.8 for k in st['detection']})
    if state['origin']!='uniform':raise ValueError('wrong origin prior')
    events=labeled(c,keep)
    actual=[sig for sig,kind,extinct in events if extinct]
    hidden=Counter(sig for sig,kind,extinct in events if not extinct)
    with TemporaryDirectory() as td:
        result,_=probe(exe,Path(td),state,'physical')
        assert result['status']=='ok'
    for arm,name in [('report','observable'),('physical','physical')]:
        calls_for_arm=boundaries(result[arm])
        row[name]=triple(actual,calls_for_arm)
        row[name+'_masked_only']=sum(((Counter(calls_for_arm)-Counter(actual))&hidden).values())
    return dict(row,status='ok',physical_truth=len(actual),masked_truth=sum(hidden.values()))

def main(exe):
    with TemporaryDirectory() as td:
        state=dict(species_tree='(A,B);',gene_tree='g;',duplication=0,transfer=0,loss=.3,eta=0,
                   origin='crown',ascertainment=True,mapping={'g':'A'},detection={'A':1,'B':.7})
        r,_=probe(exe,Path(td),state,'physical')
        k='[["g"],["B"]]'
        p=calls(r['physical'])[(k,1)]/256
        assert calls(r['report'])[(k,1)]==256 and abs(p-.5)<.10
        state['detection']['B']=1
        other,_=probe(exe,Path(td),state,'physical')
        assert calls(other['report'])==calls(other['physical'])=={(k,1):256}
    items=[(c,st) for c,st,_ in records('confirmation')]
    with ThreadPoolExecutor(4) as pool:
        mech=[r for r in pool.map(lambda x:mechanism(exe,*x),items) if r is not None]
        masks=list(pool.map(lambda x:masked(exe,*x),[x for x in items if x[0]['generator']=='undated_forward' and x[0]['regime']=='DTLX']))
    assert len(masks)==100
    save_rows(OUT/'mechanism-families.jsonl.gz',mech);save_rows(OUT/'mask-families.jsonl.gz',masks)
    arms=['returned','true_tree','plus_origin']
    result={'statuses':{arm:dict(Counter(r[arm]['status'] for r in mech)) for arm in arms},'n_with_T1':len(mech)}
    pairs=[r for r in mech if all(r[arm]['status']=='ok' for arm in arms)]
    result['joint_n']=len(pairs)
    result['all_returned']=dict(total=dict(sum((Counter(r['returned']['total']) for r in mech),Counter())),
                                hits=dict(sum((Counter(r['returned']['hits']) for r in mech),Counter())))
    result['joint']={a:{k:dict(sum((Counter(r[a][k]) for r in pairs),Counter())) for k in ('hits','total')} for a in arms}
    good=[r for r in masks if r['status']=='ok']
    result['mask']=dict(n=len(good),statuses=dict(Counter(r['status'] for r in masks)),observed_to_physical=comparison([[r['observable'],r['physical']] for r in good],good),
        masked_only=[sum(r[a+'_masked_only'] for r in good) for a in ('observable','physical')],
        physical_truth=sum(r['physical_truth'] for r in good),masked_truth=sum(r['masked_truth'] for r in good),
        observed_copies=sum(r['n_kept'] for r in good),original_copies=sum(r['n_original'] for r in good),analytic_expected=.5,analytic_sampled=p)
    write(OUT/'mechanisms.json',result);print(result['statuses'],result['mask']['n'])
if __name__=='__main__':main(Path(sys.argv[1]))
