"""Native integration replay and independent, paired ordinary-search confirmation."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import itertools
import json
from pathlib import Path
import random
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory

from inputs import HERE, OLD, OUT, ROOT
from common import key, lines, read, save_rows, sha, triple, write
from event_accuracy import native_events, truth_events
from fair_compare import engine, host
from latest_six_refresh import command
from readout import comparison
from resources import measure

KINDS=('D','T2','X')
PROBE=ROOT/'docs/validation/dtx-root-support-20261120'
PREVIOUS=ROOT/'docs/validation/loss-root-default-20261120'
CONDITION={'mixed':'unrooted_tree_and_fitted_parameters_equal_root_prior','fixed':'returned_rooted_tree_and_fitted_parameters'}


def event_votes(report, mode, types):
    assert report['status']=='ok' and report['conditioning']==CONDITION[mode]
    assert report['kinds']==types and (report['seed'],report['threshold'],report['draws_requested'])==(0,.35,256)
    result={}
    for x in report['calls']:
        f=x['feature']
        encoded=key(f)
        assert f[0] in (KINDS if types=='DT2X' else ('D','X'))
        assert encoded not in result and x['votes']/256==x['support']>=.35
        result[encoded]=x['votes']
    if report['draws_completed']==0:assert not result
    else:assert report['draws_completed']==256
    return result


def put_inputs(folder,c):
    paths={k:str(folder/k) for k in ('initial','species','alignment','mapping')}
    (folder/'initial').write_text(c['initial'])
    (folder/'species').write_text(c['species']+'\n')
    (folder/'alignment').write_text(c['fasta'])
    (folder/'mapping').write_text('gene\tspecies\n'+''.join(f'{a}\t{b}\n' for a,b in sorted(c['mapping'].items())))
    return paths


def replay(folder, binary, state, mode):
    (folder/'s').write_text(state['species_tree'])
    (folder/'g').write_text(state['gene_tree'])
    (folder/'rates').write_text(json.dumps({k:state[k] for k in ('duplication','transfer','loss')}))
    assert all(v==1 for v in state['detection'].values())
    cmd=[str(binary),'evaluate','--species-tree',str(folder/'s'),'--gene-tree',str(folder/'g'),
         '--alignment',str(folder/'alignment'),'--mapping',str(folder/'mapping'),'--datatype','dna','--model','JC',
         '--dtl-parameters',str(folder/'rates'),'--x-rate','fixed:'+str(state['eta']),'--origin',state['origin'],
         '--ascertainment','at-least-one' if state['ascertainment'] else 'none','--parameter-mode','fixed',
         '--reconciliation','DTLX','--event-support','dtx','--support-roots',mode,'--root-support','off']
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=120,check=True)
    run=json.loads(p.stdout)
    assert run['status']=='success' and abs(run['scores']['log_reconciliation']-state['log_reconciliation'])<1e-7
    return run['outputs']


def archived(binary,c,state,gold,loss):
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        put_inputs(folder,c)
        for mode in ('fixed','mixed'):
            outputs=replay(folder,binary,state,mode)
            votes=event_votes(outputs['observable_event_support'],mode,'DT2X')
            assert votes=={key(f):n for f,n in gold['votes'][mode+'256'] if n>=90}, (c['family'],mode)
            assert outputs['observable_loss_support']['calls']==loss[mode+'_calls']
    return {'family':c['family'],'status':'success'}


def counts(votes,truth,cut=.35):
    selected=[json.loads(f) for f,n in votes.items() if n/256>=cut]
    return {k:triple(truth[k],[key(f[1:]) for f in selected if f[0]==k]) for k in KINDS}


def independent(old,new,config,i,c):
    with TemporaryDirectory(prefix='aioi-native-dtx-') as tmp:
        folder=Path(tmp)
        paths=put_inputs(folder,c)
        docs={}
        row={'family':c['family'],'regime':c['regime'],'generator':c['generator'],'status':'success','cost':{}}
        for arm in (('old','new') if i%2 else ('new','old')):
            dest=folder/arm
            dest.mkdir()
            exe=old if arm=='old' else new
            args=command(dict(paths=paths,model='JC'),'aioi_DTLX',dict(path=str(exe)),config,dest)
            try:
                row['cost'][arm]=measure(args,dest/'out',dest/'err')
            except RuntimeError:
                if (dest/'aioi.run.json').exists():
                    row['status']=read(dest/'aioi.run.json')['status']
                    if row['status']!='success':return row
                raise
            docs[arm]=read(dest/'aioi.run.json')
            assert docs[arm]['status']=='success'
        a,b=docs['old'],docs['new']
        for k in ('reconciliation_state','reconciliation_state_sha256','model','scores'):
            assert a[k]==b[k],k
        assert a['search']['evaluations']==b['search']['evaluations']
        primary=b['outputs'].pop('observable_event_support')
        assert a['outputs']==b['outputs']
        dx=event_votes(primary,'mixed','DX')
        state=b['reconciliation_state']
        assert truth_events(c['species'],c['history'],c['history']['blocks'])==c['truth']
        rep=native_events(b['outputs']['reconciliation_document'])
        row['representative']={k:triple(c['truth'][k],rep[k]) for k in KINDS}
        row['state']=state
        row['representative_calls']={k:rep[k] for k in KINDS}
        for mode in ('mixed','fixed'):
            outputs=replay(folder,new,state,mode)
            votes=event_votes(outputs['observable_event_support'],mode,'DT2X')
            if mode=='mixed':
                assert dx=={f:n for f,n in votes.items() if json.loads(f)[0]!='T2'}
                assert outputs['observable_loss_support']==a['outputs']['observable_loss_support']
            row[mode]=counts(votes,c['truth'])
            row[mode+'_50']=counts(votes,c['truth'],.50)
            row[mode+'_votes']=votes
        return row


def guarded(name,fn,*args):
    try:return fn(*args)
    except (AssertionError,KeyError,ValueError,RuntimeError,subprocess.SubprocessError,TimeoutError) as exc:
        return dict(family=name,status='timeout' if isinstance(exc,(TimeoutError,subprocess.TimeoutExpired)) else 'failed',error=repr(exc))


def main(args):
    config=read(OUT/'protocol.json')
    assert sha(OUT/'inputs.jsonl.gz')==config['input_sha256'] and sha(HERE/'design.md')==config['design_sha256']
    protocol=read(OLD/'protocol.json')
    assert sha(OLD/'protocol.json')==config['reference_protocol_sha256']
    assert sha(args.previous)==read(PREVIOUS/'native-summary.json')['binary']['executable_sha256']
    stats=dict(binary=engine(args.binary),previous=engine(args.previous),host=host(),runner_sha256=sha(Path(__file__)))
    if args.panel=='replay':
        hashes=read(OLD/'checks.json')['data_sha256']
        assert sha(OLD/'family-scores.jsonl.gz')==hashes['family-scores.jsonl.gz']
        assert sha(OLD/'inputs.jsonl.gz')==protocol['input_sha256']
        assert sha(PROBE/'families.jsonl.gz')==read(PROBE/'summary.json')['rows_sha256']
        truth={c['family']:c for c in lines(OLD/'inputs.jsonl.gz')}
        expected={r['family']:r for r in lines(PROBE/'families.jsonl.gz')}
        losses={r['family']:r for r in lines(OLD/'family-scores.jsonl.gz') if r['method']=='aioi_DTLX'}
        inputs=[]
        for path in sorted(OLD.glob('fits-*.jsonl.gz')):
            assert sha(path)==hashes[path.name]
            inputs.extend((r['family'],r['raw']['reconciliation_state']) for r in lines(path) if r['method']=='aioi_DTLX')
        def work(pair):
            f,st=pair
            return guarded(f,archived,args.binary,truth[f],st,expected[f],losses[f])
    else:
        cases=list(lines(OUT/'inputs.jsonl.gz'))
        random.Random(2026112019).shuffle(cases)
        inputs=list(enumerate(cases))
        def work(pair):
            i,c=pair
            return guarded(c['family'],independent,args.previous,args.binary,config['cfg'],i,c)
    first=work(inputs[0])
    assert first['status']=='success',first
    with ThreadPoolExecutor(8) as pool:
        rows=[]
        for row in pool.map(work,inputs):
            rows.append(row)
            if len(rows)%100==0:print(len(rows),flush=True)
    assert len(rows)==len({r['family'] for r in rows})==600
    out=OUT/(args.panel+'-families.jsonl.gz')
    save_rows(out,rows)
    good=[r for r in rows if r['status']=='success']
    stats.update(planned=len(rows),paired=len(good),statuses=dict(Counter(r['status'] for r in rows)),rows_sha256=sha(out))
    if good and args.panel=='independent':
        def contrast(group,left,right):
            return {k:comparison([[r[left][k],r[right][k]] for r in group],group) for k in KINDS}
        stats['contrast']=contrast(good,'fixed','mixed')
        stats['majority']=contrast(good,'fixed_50','mixed_50')
        stats['rep_to_mixed']=contrast(good,'representative','mixed')
        stats['generators']={g:contrast([r for r in good if r['generator']==g],'fixed','mixed') for g in sorted({r['generator'] for r in good})}
        stats['resources']={arm:dict(wall=median(r['cost'][arm]['wall'] for r in good),
            cpu=median(r['cost'][arm]['cpu'] for r in good),rss_mib=median(r['cost'][arm]['rss'] for r in good)/2**20,
            total_wall=sum(r['cost'][arm]['wall'] for r in good)) for arm in ('old','new')}
    write(OUT/(args.panel+'.json'),stats)
    assert len(good)==600,stats['statuses']

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('panel',choices=['replay','independent'])
    ap.add_argument('binary',type=Path)
    ap.add_argument('previous',type=Path)
    main(ap.parse_args())
