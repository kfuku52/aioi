"""Check the native default and its cost against paired off and original-seed calls."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import platform
import random
from tempfile import TemporaryDirectory

import numpy as np

from histories import BASE, OUT, lines, records, sha, triple
from event_accuracy import native_events
from latest_six_refresh import command
from readout import comparison
from resources import measure

def calls(report):
    assert report['status']=='ok' and report['threshold']==.35 and report['draws_requested']==256
    result={}
    for row in report['calls']:
        signature=json.dumps([row['gene_clade'],row['species_clade']],separators=(',',':'))
        key=(signature,row['occurrence'])
        assert key not in result and row['votes']/256==row['support']>=.35
        result[key]=row['votes']
    return result


def family(index, item, binary, cfg, archived):
    c,state,pred=item
    name=c['family']
    row=dict(family=name,regime=c['regime'],generator=c['generator'],status='failed')
    try:
        with TemporaryDirectory(prefix='aioi-native-loss-') as td:
            folder=Path(td)
            paths={key:str(folder/key) for key in ['species','initial','alignment','mapping']}
            Path(paths['species']).write_text(c['species']+'\n')
            Path(paths['initial']).write_text(c['initial'])
            Path(paths['alignment']).write_text(c['fasta'])
            Path(paths['mapping']).write_text('gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in sorted(c['mapping'].items())))
            args=command(dict(paths=paths,model='JC'),'aioi_DTLX',dict(path=str(binary)),cfg,folder)
            baseline=None
            for arm in (('default','off') if index%2 else ('off','default')):
                cost=measure(args+(['--loss-support-draws','0'] if arm=='off' else []),folder/'log',folder/'err')
                run=json.loads((folder/'aioi.run.json').read_text())
                assert run['status']=='success' and run['reconciliation_state']==state
                assert native_events(run['outputs']['reconciliation_document'])==pred
                report=run['outputs'].pop('observable_loss_support')
                signature=[run['outputs'],run['scores'],run['model'],run['reconciliation_state_sha256']]
                if baseline is not None: assert baseline==signature
                baseline=signature
                if arm=='default':
                    assert report['seed']==0 and report['complete_detection']
                    assert report['draws_completed']==(256 if state['loss']>0 else 0)
                    counts=calls(report)
                    row['supported']=triple(c['truth']['Lobs'],[key for key,level in counts])
                else: assert report=={'status':'disabled'}
                row[arm]=cost
                for output in folder.glob('aioi.*'):output.unlink()
            seed=int.from_bytes(hashlib.sha256(('confirmation'+name).encode()).digest()[:4],'big')
            for k in ['gene_tree','species_tree']:(folder/k).write_text(state[k])
            rates={k:state[k] for k in ['duplication','transfer','loss']}
            (folder/'rates').write_text(json.dumps(rates))
            replay=[str(binary),'evaluate','--reconciliation','DTLX','--model','JC','--datatype','dna',
                    '--alignment',paths['alignment'],'--mapping',paths['mapping'],'--species-tree',str(folder/'species_tree'),
                    '--gene-tree',str(folder/'gene_tree'),'--dtl-parameters',str(folder/'rates'),'--parameter-mode','fixed',
                    '--x-rate',"fixed:"+str(state['eta']),'--origin',state['origin'],'--ascertainment','at-least-one' if state['ascertainment'] else 'none',
                    '--root-support','off','--loss-support-seed',str(seed)]
            measure(replay,folder/'replay',folder/'err')
            result=json.loads((folder/'replay').read_text())
            assert abs(result['scores']['log_reconciliation']-state['log_reconciliation'])<1e-7
            assert calls(result['outputs']['observable_loss_support'])=={
                (key,i+1):n for key,levels in archived[name].items() for i,n in enumerate(levels) if n/256>=.35}
            row['representative']=triple(c['truth']['Lobs'],pred['Lobs'])
            row['status']='success'
    except Exception as exc:
        row.update(status='timeout' if isinstance(exc,TimeoutError) else 'failed',error=repr(exc))
    return row


def main(binary,smoke):
    assert platform.system()=='Darwin'
    protocol=json.loads((BASE/'protocol.json').read_text())
    checks=json.loads((OUT/'verification.json').read_text())
    archive=OUT/'confirmation.jsonl.gz'
    assert sha(archive)==checks['inventories'][archive.name]
    archived={r['family']:r['votes'] for r in lines(archive)}
    cases=list(records('confirmation'))
    assert len(cases)==len(archived)==1200
    random.Random(2026112003).shuffle(cases)
    work=lambda t: family(*t,binary,protocol['cfg'],archived)
    warmup=work((0,next(c for c in cases if c[1]['loss']>0)))
    assert warmup['status']=='success',warmup
    if smoke:
        print(warmup);return
    rows=[]
    with ThreadPoolExecutor(8) as pool:
        for r in pool.map(work,enumerate(cases)):
            rows.append(r)
            if len(rows)%120==0: print(len(rows),Counter(x['status'] for x in rows),flush=True)
    path=OUT/'native-default-families.jsonl.gz'
    with gzip.open(path,'wt') as f:
        for r in rows:f.write(json.dumps(r,separators=(',',':'))+'\n')
    assert Counter(r['status'] for r in rows)=={'success':1200}
    summary=dict(families=len(rows),statuses=dict(Counter(r['status'] for r in rows)),workers=8,
        binary_sha256=sha(binary),rows_sha256=sha(path),protocol_sha256=sha(BASE/'protocol.json'),
        original_votes_sha256=sha(archive),machine=platform.platform(),archived_seed_matches=len(rows),
        loss=comparison([[r['representative'],r['supported']] for r in rows],rows),cost={})
    for metric in ['wall','cpu','rss']:
        v=np.array([[r[a][metric] for a in ('off','default')] for r in rows])
        if metric=='rss':v=v/2**20
        summary['cost'][metric]=dict(off_median=np.median(v[:,0]),default_median=np.median(v[:,1]),
            paired_median_delta=np.median(v[:,1]-v[:,0]),paired_median_ratio=np.median(v[:,1]/v[:,0]),
            aggregate_ratio=v[:,1].sum()/v[:,0].sum())
    loss=summary['loss']
    summary['accuracy_gate_passed']=bool(loss['precision']['change']>=0 and loss['recall']['ci'][0]>0)
    (OUT/'native-default.json').write_text(json.dumps(summary,indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('binary',type=Path);p.add_argument('--smoke',action='store_true')
    args=p.parse_args();main(args.binary.resolve(),args.smoke)
