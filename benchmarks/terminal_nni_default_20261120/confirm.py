"""Replay the 432 sealed families through the public infer command."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory
import traceback
import statistics

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/'docs/validation/terminal-nni-default-20261120'
PREV=ROOT/'docs/validation/nonreversible-nni-20261120'
sys.path.insert(0,str(HERE.parent/'nonreversible_initial_spr_20261120'))
from paired import CFG,canonical,endpoint,family_rows,inputs,key,measure,parse,public_fit,sha,summary,triple,host
from latest_six_refresh import command


def run_case(item,prior,binary):
    index,case=item
    r={k:case[k] for k in ('family','condition','generator','regime')}
    arm='prepare'
    try:
        with TemporaryDirectory(prefix='terminal038-') as tmp:
            folder=Path(tmp);paths=inputs(folder,case)
            truth=summary(parse(case['truth_root']))
            order=('auto','off') if index%2 else ('off','auto')
            for arm in order:
                d=folder/arm;d.mkdir()
                args=command(dict(paths=paths,model='JC'),'aioi_DTLX',dict(path=str(binary)),CFG,d)
                args[args.index('--root-support')+1]='conditional'
                args+=['--event-support','dtx']
                if arm=='off': args+=['--terminal-nni','off']
                cost=measure(args,d/'stdout',d/'stderr')
                doc=json.loads((d/'aioi.run.json').read_text())
                assert doc['status']=='success'
                term=doc['terminal_nni']
                assert term['status']==('complete' if arm=='auto' else 'off')
                st=doc['reconciliation_state']
                assert all(st[k]==prior['fitted'][k] for k in prior['fitted'])
                tree=doc['outputs']['gene_tree_newick']
                old=prior['C' if arm=='auto' else 'A']
                assert canonical(tree)==canonical(old['tree']), (arm,tree,old['tree'])
                assert summary(parse(st['gene_tree']))==summary(parse(tree))
                assert abs(doc['scores']['log_reconciliation']-st['log_reconciliation'])<1e-7
                events=doc['outputs']['observable_event_support']
                mixed=triple(case['truth_T2'],[key(c['feature'][1:]) for c in events['calls'] if c['feature'][0]=='T2'])
                assert events['threshold']==.35 and events['status']=='ok'
                if arm=='off':
                    assert mixed==prior['original_mixed_T2']
                else:
                    assert abs(term['selection_joint']-old['objective'])<1e-7
                    assert term['moves']==old['moves'] and term['sweeps']==old['sweeps']
                    fixed,_=public_fit(binary,paths,d,tree,st,'events')
                    tt=fixed['outputs']['observable_event_support']['calls']
                    counts=triple(case['truth_T2'],[key(c['feature'][1:]) for c in tt if c['feature'][0]=='T2'])
                    assert counts==old['T2']
                    r['fixed_T2']=counts
                r[arm]=dict(**endpoint(tree,truth),T2=mixed,cost=cost,term=term,exact=(tree==old['tree']))
        r['status']='success'
    except Exception as e:
        r.update(status='timeout' if isinstance(e,TimeoutError) else 'partial' if 'exit 6:' in str(e) else 'failed',
                 stage=arm,error=traceback.format_exc(limit=3))
    return r


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('binary',type=Path);ap.add_argument('--smoke',action='store_true')
    args=ap.parse_args()
    audit=json.loads((PREV/'audit.json').read_text())['sha256']
    for name in ('inputs.jsonl.gz','families.jsonl.gz','fixed-calls.jsonl.gz'):
        assert sha(PREV/name)==audit[name]
    prior={r['family']:r for r in family_rows()}
    with gzip.open(PREV/'inputs.jsonl.gz','rt') as f: cases=list(map(json.loads,f))
    items=list(enumerate(cases));assert len(items)==len(prior)==432
    random.Random(38011).shuffle(items)
    def run(x):return run_case(x,prior[x[1]['family']],args.binary)
    if args.smoke:
        for i in [next(i for i,c in enumerate(cases) if c['family'].endswith('asymmetree-DTLX-033')),0]:
            r=run((i,cases[i]));print(r.get('error',r['status']),flush=True)
            assert r['status']=='success'
        sys.exit()
    with ThreadPoolExecutor(6) as pool,gzip.open(OUT/'families.pending.gz','xt') as f:
        rows=[]
        for r in pool.map(run,items):
            rows.append(r);f.write(json.dumps(r,separators=(',',':'))+'\n')
            if len(rows)%72==0:print(len(rows),dict(Counter(x['status'] for x in rows)),flush=True)
    (OUT/'families.pending.gz').rename(OUT/'families.jsonl.gz')
    report={'status':dict(Counter(r['status'] for r in rows)),'binary':sha(args.binary),'host':host(),'workers':6,
            'source':sha(HERE/'confirm.py'),'inputs':audit['inputs.jsonl.gz'],'families':sha(OUT/'families.jsonl.gz')}
    for cond in ['all','circulation','reversible','off_axis','gc_shift']:
        rr=[r for r in rows if r['status']=='success' and (r['condition']==cond or cond=='all')]
        report[cond]={'n':len(rr)}
        for arm in ['auto','off']:
            t=list(map(sum,zip(*(r[arm]['T2'] for r in rr))))
            report[cond][arm]=dict(root=sum(r[arm]['root'] for r in rr),rf=statistics.mean(r[arm]['rf'] for r in rr),
                T2=t,F1=2*t[0]/(2*t[0]+t[1]+t[2]),wall=statistics.median(r[arm]['cost']['wall'] for r in rr),
                cpu=statistics.median(r[arm]['cost']['cpu'] for r in rr),rss_mib=statistics.median(r[arm]['cost']['rss']/2**20 for r in rr))
        report[cond]['paired_wall_ratio']=statistics.median(r['auto']['cost']['wall']/r['off']['cost']['wall'] for r in rr)
    (OUT/'panel.json').write_text(json.dumps(report,indent=2)+'\n')
