"""Paired family searches, independent public-CLI rescoring, and exact T2 calls."""
import argparse
import gzip
import json
import math
import random
import sys
import traceback
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from itertools import permutations

from generate_panel import HERE, OUT, ROOT
from confirm import infer, inputs, key, lines, measure, parse, sha, summary, triple, host
CFG = json.loads((ROOT/'docs/validation/native-event-support-20261120/protocol.json').read_text())['cfg']


def directed(doc, case):
    support = doc['outputs']['observable_event_support']
    assert support['status'] == 'ok'
    calls = [key(c['feature'][1:]) for c in support['calls'] if c['feature'][0] == 'T2']
    return triple(case['truth_T2'], calls)


def read_fixed(binary, folder, paths, state):
    args = [str(binary), 'evaluate', '--gene-tree', str(folder/'fit'), '--model', 'JC',
            '--alignment', paths['alignment'], '--mapping', paths['mapping'], '--species-tree', paths['species'],
            '--datatype', 'dna', '--reconciliation', 'DTLX', '--parameter-mode', 'fixed',
            '--dtl-parameters', str(folder/'rates'), '--x-rate', 'fixed:'+str(state['eta']),
            '--origin', state['origin'], '--ascertainment', 'at-least-one' if state['ascertainment'] else 'none',
            '--event-support', 'dtx', '--support-roots', 'fixed', '--root-support', 'off']
    cost = measure(args, folder/'out', folder/'err')
    fixed = json.loads((folder/'out').read_text())
    args[args.index('--support-roots')+1] = 'mixed'
    args[args.index('--root-support')+1] = 'conditional'
    args.extend(['--root-evidence','joint'])
    measure(args, folder/'out', folder/'err')
    diag = json.loads((folder/'out').read_text())
    return fixed, diag, cost


def evaluate_family(item, binary, probe):
    idx, case = item
    row = {k: case[k] for k in ('family','condition','generator','regime')}
    row.update(tips=len(case['mapping']), n_truth_t=len(case['truth_T2']), status='missing')
    stage = 'ordinary'
    try:
        with TemporaryDirectory(prefix='nni037-') as tmp:
            folder = Path(tmp)
            paths = inputs(folder, case)
            fit, row['ordinary_cost'] = infer(folder, paths, binary, CFG)
            state = fit['reconciliation_state']
            row['fitted'] = {k:state[k] for k in ('duplication','transfer','loss','eta','origin','ascertainment')}
            row['original_mixed_T2'] = directed(fit, case)
            (folder/'rates').write_text(json.dumps({k:state[k] for k in ('duplication','transfer','loss')}))
            (folder/'original').write_text(state['gene_tree'])
            cmd = [str(probe), str(folder/'original'), paths['alignment'],paths['species'],paths['mapping'],
                   *[str(state[k]) for k in ('duplication','transfer','loss','eta','origin')], str(int(state['ascertainment']))]
            row['A'] = dict(tree=state['gene_tree'])
            for arm in list(permutations('BCR'))[idx % 6]:
                stage = arm
                cost = measure(cmd+[arm], folder/'out', folder/'err')
                scores, tree = (folder/'out').read_text().splitlines()
                start, obj, seq, rec, moves, sweeps, neighbors, evaluations, impossible = scores.split()
                row[arm] = dict(tree=tree, start=float(start), objective=float(obj), sequence=float(seq),
                                reconciliation=float(rec), moves=int(moves), sweeps=int(sweeps), neighbors=int(neighbors),
                                evaluations=int(evaluations), impossible=int(impossible), search_cost=cost)
                assert int(neighbors) == 2*(row['tips']-3)*int(sweeps)
                assert float(obj) >= float(start)-1e-7
            assert abs(row['C']['start']-row['B']['objective']) < 1e-7
            truth = summary(parse(case['truth_root']))
            for arm in 'ABCR':
                stage = 'verify_'+arm
                score = row[arm]
                (folder/'fit').write_text(score['tree'])
                est = summary(parse(score['tree']))
                assert est[0] == truth[0] and len(est[2]) == len(truth[2]) == row['tips']-3
                score['rf'] = len(est[2]^truth[2])/(2*len(truth[2]))
                score['root'] = int(est[3]==truth[3])
                if arm=='B':
                    assert est[2] == summary(parse(row['A']['tree']))[2]
                fixed, doc, score['rescore_cost'] = read_fixed(binary,folder,paths,state)
                score['T2'] = directed(fixed,case)
                roots = doc['root_support']['roots']
                assert len(roots) == 2*row['tips']-3
                actual, = [r for r in roots if r['returned_root']]
                usable = [r for r in roots if r['log_reconciliation'] is not None]
                if arm=='R':
                    expected = doc['scores']['log_sequence'] + max(r['log_reconciliation'] for r in usable)
                else:
                    expected = max(r['log_sequence_circulation']+r['log_reconciliation'] for r in usable)
                if arm!='A':
                    assert abs(expected-score['objective']) < 1e-6, (expected,score['objective'])
                    assert abs(actual['log_reconciliation']-score['reconciliation']) < 1e-6
                    ll = doc['scores']['log_sequence'] if arm=='R' else actual['log_sequence_circulation']
                    assert abs(ll-score['sequence']) < 1e-6
                if arm=='A':
                    assert abs(doc['scores']['log_reconciliation']-fit['scores']['log_reconciliation']) < 1e-6
                    assert abs(doc['scores']['log_sequence']-fit['scores']['log_sequence']) < 1e-6
            row['status'] = 'success'
    except Exception as exc:
        row.update(status='timeout' if isinstance(exc,TimeoutError) else 'partial' if 'exit 6:' in str(exc) else 'failed',
                   failed_stage=stage, error=traceback.format_exc(limit=3))
    return row


def verify_neighbors(probe, cases):
    import subprocess
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/'tree'
        for tree in ['((a:.2,b:.1):.2,(c:.3,d:.4):.2);','(a:.1,(b:.1,(c:.1,(d:.1,e:.1):.1):.1):.1);',
                     '((e:.1,d:.1):.1,(c:.1,(b:.1,a:.1):.1):.1);']+[c['initial'] for c in cases[:12]]:
            path.write_text(tree)
            out = subprocess.check_output([probe,str(path),*['-']*9,'list'],text=True).splitlines()
            labels, _, splits, _ = summary(parse(tree))
            alternatives = [frozenset(summary(parse(t))[2]) for t in out]
            assert len(set(alternatives)) == len(out) == 2*(len(labels)-3)
            assert all(len(s.symmetric_difference(splits)) == 2 for s in alternatives)


if __name__ == '__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('binary',type=Path); ap.add_argument('probe',type=Path)
    ap.add_argument('--smoke',action='store_true')
    args=ap.parse_args()
    cases=list(lines(OUT/'inputs.jsonl.gz'))
    assert len(cases)==432
    verify_neighbors(args.probe,cases)
    items=list(enumerate(cases))
    random.Random(16837).shuffle(items)
    if args.smoke:
        r=evaluate_family(items[0],args.binary,args.probe)
        print(r.get('error', {k:r.get(k,{}).get('objective') for k in 'ABCR'}))
        sys.exit(r['status']!='success')
    pending=OUT/'families.pending.jsonl.gz'
    with ThreadPoolExecutor(6) as pool, gzip.open(pending,'xt') as out:
        counts=Counter()
        for i,r in enumerate(pool.map(lambda x:evaluate_family(x,args.binary,args.probe),items),1):
            out.write(json.dumps(r,separators=(',',':'))+'\n')
            counts[r['status']]+=1
            if i%48==0: print(i,dict(counts),flush=True)
    pending.rename(OUT/'families.jsonl.gz')
    manifest=dict(status=dict(counts),host=host(),workers=6,cfg=CFG,paths=[str(args.binary),str(args.probe)],
                  sha256={p.name:sha(p) for p in [args.binary,args.probe,HERE/'probe.cpp',HERE/'run.py',
                          HERE/'generate_panel.py',HERE/'design.md',OUT/'inputs.jsonl.gz',OUT/'families.jsonl.gz']})
    (OUT/'run.json').write_text(json.dumps(manifest,indent=2)+'\n')
