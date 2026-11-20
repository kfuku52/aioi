"""Paired normal-search fit, with three reporting passes on its identical state."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import permutations
import math
import random
from tempfile import TemporaryDirectory
from inputs import HERE, OUT, ROOT, gzip, json, Path, sys
sys.path.insert(0, str(HERE.parent/'loss_validation_20261119'))
from histories import lines, sha, triple
from resources import measure
from latest_six_refresh import command
from trees import parse, summary
from fair_compare import engine, host
from event_accuracy import key

ARMS = ('reconciliation','sequence','joint')

def run_case(index, case, binary, config):
    row = {k:case[k] for k in ('family','regime','generator','condition')}
    row.update(status='missing', positives=len(case['truth_T2']), arms={})
    phase='search'
    try:
        with TemporaryDirectory(prefix='aioi-nr-') as tmp:
            folder=Path(tmp)
            files={k:str(folder/k) for k in ('initial','species','alignment','mapping')}
            for k in ('species','initial'):
                Path(files[k]).write_text(case[k])
            Path(files['alignment']).write_text(case['fasta'])
            Path(files['mapping']).write_text('gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in sorted(case['mapping'].items())))
            args=command(dict(paths=files,model='JC'),'aioi_DTLX',dict(path=str(binary)),config,folder)
            args[args.index('--root-support')+1]='conditional'
            args+=['--event-support','dtx']
            row['search_cost']=measure(args,folder/'out',folder/'err')
            search=json.loads((folder/'aioi.run.json').read_text())
            st=search['reconciliation_state']
            assert search['status']=='success'
            (folder/'rates').write_text(json.dumps({k:st[k] for k in ('duplication','transfer','loss')}))
            (folder/'fit').write_text(st['gene_tree'])
            truth_root=summary(parse(case['truth_root']))[3]
            for arm in list(permutations(ARMS))[index%6]:
                phase=arm
                args=[str(binary),'evaluate','--alignment',files['alignment'],'--mapping',files['mapping'],
                      '--species-tree',files['species'],'--gene-tree',str(folder/'fit'),'--model','JC','--datatype','dna',
                      '--parameter-mode','fixed','--reconciliation','DTLX','--dtl-parameters',str(folder/'rates'),
                      '--x-rate','fixed:'+str(st['eta']),'--origin',st['origin'],
                      '--ascertainment','at-least-one' if st['ascertainment'] else 'none',
                      '--event-support','dtx','--root-evidence',arm]
                cost=measure(args,folder/'out',folder/'err')
                doc=json.loads((folder/'out').read_text())
                assert doc['status']=='success' and abs(doc['scores']['log_reconciliation']-search['scores']['log_reconciliation'])<1e-7
                assert abs(doc['scores']['log_sequence']-search['scores']['log_sequence'])<1e-6
                roots=doc['root_support']['roots']
                assert abs(sum(r['weight'] for r in roots)-1)<1e-10
                if arm!='reconciliation':
                    assert abs(sum(r['event_sampling_weight'] for r in roots)-1)<1e-10
                weights={summary(parse(r['gene_tree_newick']))[3]:r['weight'] for r in roots}
                assert len(weights)==len(roots)
                tied=[k for k,w in weights.items() if w>=max(weights.values())*math.exp(-1e-9)]
                events=doc['outputs']['observable_event_support']
                assert events['status']=='ok'
                calls=[key(c['feature'][1:]) for c in events['calls'] if c['feature'][0]=='T2']
                if arm=='reconciliation':
                    assert sorted((k['feature'],k['votes']) for k in events['calls'])==sorted((k['feature'],k['votes']) for k in search['outputs']['observable_event_support']['calls'])
                row['arms'][arm]=dict(cost=cost,root=(truth_root in tied)/len(tied),
                     available=truth_root in weights,mass=weights.get(truth_root,0),T2=triple(case['truth_T2'],calls))
            row['status']='success'
    except (TimeoutError,RuntimeError,AssertionError,ValueError,KeyError) as err:
        row.update(status='timeout' if isinstance(err,TimeoutError) else
                   'partial' if 'exit 6:' in str(err) else 'failed', phase=phase, error=repr(err))
    return row

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('binary',type=Path)
    parser.add_argument('--smoke',action='store_true')
    args=parser.parse_args()
    cases=list(lines(OUT/'inputs.jsonl.gz'))
    assert len({c['family'] for c in cases})==324 and set(Counter(c['condition'] for c in cases).values())=={108}
    cfg=json.loads((ROOT/'docs/validation/native-event-support-20261120/protocol.json').read_text())['cfg']
    random.Random(370101).shuffle(cases)
    warm=run_case(0,cases[0],args.binary,cfg)
    if warm['status']!='success': raise RuntimeError(warm)
    if args.smoke: print(warm); sys.exit()
    with ThreadPoolExecutor(6) as workers:
        rows=list(workers.map(lambda p:run_case(*p,args.binary,cfg),enumerate(cases)))
    with gzip.open(OUT/'families.jsonl.gz','wt') as out:
        for r in rows: out.write(json.dumps(r)+'\n')
    evidence=dict(binary=engine(args.binary),host=host(),workers=6,statuses=dict(Counter(r['status'] for r in rows)),
                  hashes={p.name:sha(p) for p in [HERE/'design.md',HERE/'inputs.py',Path(__file__),OUT/'inputs.jsonl.gz',OUT/'families.jsonl.gz']})
    (OUT/'run.json').write_text(json.dumps(evidence,indent=2)+'\n')
    print(evidence['statuses'])
