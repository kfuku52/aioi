"""Validate and score paired fixed/mixed DTLX event calls on the archived 600 families."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
import subprocess

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'loss_roots_20261120'))
from common import ROOT, OUT as PRIOR, key, lines, read, save_rows, sha, triple, write
from event_accuracy import native_events, truth_events
from readout import comparison

OUT = ROOT/'docs/validation/dtx-root-support-20261120'
KINDS = ('D','T2','X')
SCENARIOS = {'primary': (256,.35), 'higher_draws': (1024,.35), 'majority': (256,.50)}


def verify_example(example):
    direct = native_events(example['document'])
    sample = example['events']
    for kind in KINDS:
        assert sorted(key(f[1:]) for f in sample if f[0]==kind)==sorted(direct[kind])
    return {kind:len(direct[kind]) for kind in KINDS}


def analyze(exe,case,fit,prior):
    state=fit['raw']['reconciliation_state']
    truth=case['truth']
    assert truth_events(case['species'],case['history'],case['history']['blocks'])==truth
    representative=native_events(fit['raw']['outputs']['reconciliation_document'])
    assert representative==fit['pred']
    with TemporaryDirectory(prefix='aioi-dtx-roots-') as tmp:
        path=Path(tmp)/'state.json'
        path.write_text(json.dumps(state))
        proc=subprocess.run([str(exe),str(path)],capture_output=True,text=True,timeout=120,check=True)
    result=json.loads(proc.stdout)
    for a,b in zip(result['edges'],prior['root_weights'],strict=True):
        assert a['side']==b['side'] and a['draws']==b['draws'] and abs(a['weight']-b['weight'])<1e-8
    row={'family':case['family'],'generator':case['generator'],'regime':case['regime'],
         'root_correct':prior['root_correct'],'status':'success'}
    row['sampled_feature_checks']={mode:verify_example(result[mode+'_check']) for mode in ('fixed','mixed')}
    row['representative']={k:triple(truth[k],representative[k]) for k in KINDS}
    assert all(row['representative'][k]==prior[k] for k in KINDS)
    row['votes']={m:result[m] for m in ('fixed256','mixed256','fixed1024','mixed1024')}
    for scenario,(draws,cut) in SCENARIOS.items():
        row[scenario]={}
        for mode in ('fixed','mixed'):
            entries=row['votes'][mode+str(draws)]
            assert all(f[0] in KINDS and 0<n<=draws for f,n in entries)
            selected=[f for f,n in entries if n/draws>=cut]
            row[scenario][mode]={k:triple(truth[k],[key(f[1:]) for f in selected if f[0]==k]) for k in KINDS}
    return row


def summarize(rows,scenario):
    return {k:comparison([[r[scenario]['fixed'][k],r[scenario]['mixed'][k]] for r in rows],rows) for k in KINDS}


def main(exe):
    digests=read(PRIOR/'checks.json')['data_sha256']
    scores=PRIOR/'family-scores.jsonl.gz'
    inputs=PRIOR/'inputs.jsonl.gz'
    assert sha(inputs)==digests[inputs.name] and sha(scores)==digests[scores.name]
    cases={c['family']:c for c in lines(inputs)}
    prior={r['family']:r for r in lines(scores) if r['method']=='aioi_DTLX'}
    rows=[]
    def work(fit):
        name=fit['family']
        try:
            assert fit['status']=='success'
            return analyze(exe,cases[name],fit,prior[name])
        except (AssertionError,KeyError,ValueError,subprocess.SubprocessError) as e:
            return dict(family=name,status='timeout' if isinstance(e,subprocess.TimeoutExpired) else 'failed',
                        error=repr(e),stderr=getattr(e,'stderr',None))
    with ThreadPoolExecutor(8) as pool:
        for i,path in enumerate(sorted(PRIOR.glob('fits-*.jsonl.gz'))):
            assert sha(path)==digests[path.name]
            fits=[r for r in lines(path) if r['method']=='aioi_DTLX']
            rows.extend(pool.map(work,fits))
            if i==0 and all(r['status']!='success' for r in rows):raise RuntimeError(rows[0])
            print('Families processed',len(rows),flush=True)
    assert len(rows)==len({r['family'] for r in rows})==600 and set(cases)=={r['family'] for r in rows}
    save_rows(OUT/'families.jsonl.gz',rows)
    good=[r for r in rows if r['status']=='success']
    stats={'planned':600,'paired':len(good),'statuses':dict(Counter(r['status'] for r in rows)),
           'probe_sha256':sha(exe),'source_sha256':{p.name:sha(p) for p in [HERE/'design.md',HERE/'probe.cpp',Path(__file__)]},
           'input_study_verification_sha256':sha(PRIOR/'checks.json'),'rows_sha256':sha(OUT/'families.jsonl.gz')}
    if good:
        stats['contrasts']={s:summarize(good,s) for s in SCENARIOS}
        stats['generators']={g:summarize([r for r in good if r['generator']==g],'primary') for g in sorted({r['generator'] for r in good})}
        stats['representative_to_mixed']={k:comparison([[r['representative'][k],r['primary']['mixed'][k]] for r in good],good) for k in KINDS}
        stats['sampled_signatures_audited']={k:sum(r['sampled_feature_checks'][m][k] for r in good for m in ('fixed','mixed')) for k in KINDS}
    write(OUT/'summary.json',stats)
    if len(good)!=600:raise RuntimeError(f'Incomplete paired audit: {stats["statuses"]}')


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())
