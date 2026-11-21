"""Audit exact fitted inventories; score family-paired changes in event recovery and cost."""
import gzip
import json
import math
import subprocess
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from common import (HERE,OUT,BASE,SUFFIX,SETTINGS,METHODS,TYPES,inputs,key,sha,source_check,encode_views,
                    native_fixed,fair,variable_rates,fixed_suffix,multi)
import sys
sys.path.insert(0, str(HERE.parent / "generax_matched_cds_20261121"))
from analyze import score,aggregate,interval,resample,samples,dumpcsv,EVENTS,METRICS,STATUS
import numpy as np

GROUPS=(('original','dna'),('original','aa'),('original','codon'),('invariant25','dna'))
CONTRASTS=(('I','equal'),('G4','equal'),('R4','equal'),('R4','G4'),('G4I','G4'),('R4I','R4'))
B=4000


def inventory(cases):
    protocol=json.loads((OUT/'protocol.json').read_text())
    assert protocol['engines']==source_check()['engines'] and protocol['design']==sha(HERE/'design.md')
    assert all(sha(HERE/k)==v for k,v in protocol['scripts'].items())
    receipt=json.loads((OUT/'inventory.json').read_text())
    assert receipt['protocol']==sha(OUT/'protocol.json') and len(receipt['digests'])==96
    rows={}
    for name,digest in receipt['digests'].items():
        p=OUT/name
        assert sha(p)==digest and json.loads(p.with_suffix('.receipt.json').read_text())==dict(protocol=receipt['protocol'],sha256=digest)
        with gzip.open(p,'rt') as f:
            for line in f:
                r=json.loads(line); k=key(r)
                assert k not in rows
                rows[k]=r
    expected={(p,f,t,m,s) for p,f in cases for t in (TYPES if p=="original" else ("dna",)) for m,s in product(METHODS,SETTINGS)}
    assert len(rows)==17280 and set(rows)==expected and Counter(r['status'] for r in rows.values())==receipt['statuses']
    assert set(receipt['statuses']).issubset(STATUS)
    return rows,protocol


def audit_input(cases):
    from verify_shared_cds import inputs as verify_inputs,as_dict
    for panel in ('original','invariant25'):
        verify_inputs([c for (p,_),c in cases.items() if p==panel])
    for (p,f),c in cases.items():
        if p=='original':continue
        a=cases['original',f]
        assert all(a[k]==c[k] for k in ('seed','mapping','species','true_tree','truth'))
        old,new=map(as_dict,(a['cds'],c['cds']))
        mask=set(c['invariant_columns'])
        assert len(mask)==75 and max(mask)<300 and min(mask)>=0
        for i in range(300):
            if i in mask:
                assert len({s[3*i:3*i+3] for s in new.values()})==1
            else:
                assert all(new[g][3*i:3*i+3]==old[g][3*i:3*i+3] for g in new)


def codon_check(task):
    r,c,binary=task
    setting=r['setting'];cal=r['calibration']
    assert r['requested_model']==multi('$TMP/Q')+fixed_suffix(cal,setting)
    with tempfile.TemporaryDirectory(prefix='aioi-asrv-check-') as tmp:
        d=Path(tmp)
        for n,s in [('fa',c['cds']),('g',r['returned_tree']),('st',c['species']),
                    ('map','gene\tspecies\n'+''.join(f'{g}\t{v}\n' for g,v in sorted(c['mapping'].items())))]:
            (d/n).write_text(s)
        args=[binary,'evaluate','--alignment',d/'fa','--species-tree',d/'st','--gene-tree',d/'g','--mapping',d/'map',
              '--datatype','codon','--model',BASE['codon']+SUFFIX[setting],'--parameter-mode','fixed','--reconciliation','none','--root-support','off',
              '--kappa',str(cal['kappa']),'--omega',str(cal['omega']),'--codon-frequencies',','.join(map(str,cal['codon_composition'])),*native_fixed(cal,setting)]
        proc=subprocess.run(args,capture_output=True,text=True,cwd=d,env=fair.ENV,timeout=120,check=True)
        aioi=json.loads(proc.stdout)['scores']['log_sequence']; gene=float(r['stats'].split()[0])
    tol=.005+.5*10**(math.floor(math.log10(abs(gene)))-5)
    return dict(setting=setting,method=r['method'],family=r['family'],diff=aioi-gene,tol=tol,ok=abs(aioi-gene)<=tol)


def partial_stop(task):
    r,c = task
    result=dict(panel=r['panel'],family=r['family'],type=r['type'],method=r['method'],setting=r['setting'])
    stage=r['stages'][-1]
    if not r['method'].startswith('aioi') or stage['label']!='search':
        return dict(result,replay='unavailable')
    with tempfile.TemporaryDirectory(prefix='aioi-asrv-stop-') as tmp:
        d=Path(tmp)
        source={'seq':encode_views(c)[0][r['type']],'st':c['species'],'nj':c['initial'],
                'map':'gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in sorted(c['mapping'].items())),
                'dtl':json.dumps(dict(duplication=.1,loss=.2,transfer=.1 if 'T' in r['method'].split('_')[1] else 0.))}
        for name,contents in source.items():(d/name).write_text(contents)
        args=[v.replace('$TMP',str(d)) for v in stage['args']]
        try:
            proc=subprocess.run(args,cwd=d,env=fair.ENV,capture_output=True,text=True,timeout=180)
            doc=json.loads(proc.stdout)
            return dict(result,replay=proc.returncode,stop=doc.get('search',{}).get('stop_reason'),status=doc.get('status'))
        except (ValueError, subprocess.TimeoutExpired) as e:
            return dict(result,replay=type(e).__name__)


def description(c,r):
    s=score(c,r);s.update(panel=r['panel'],setting=r['setting'],pinv=None,alpha=None,log_sequence=None)
    if r['status']=='success':
        setting=r['setting'];m=r.get('model',r.get('calibration'))
        if m:
            assert m['substitution']==BASE[r['type']]+SUFFIX[setting]
            assert len(m['category_rates'])==(4 if setting.startswith(('R4','G4')) else 1)+('I' in setting)
            if 'I' in setting:
                s['pinv']=m['invariant_fraction']
                assert m['category_rates'][0]==0 and abs(m['category_weights'][0]-s['pinv'])<1e-9
            if setting.startswith('G4'):s['alpha']=m['gamma_shape']
        s['log_sequence']=r['scores']['log_sequence'] if 'scores' in r else float(r['stats'].split()[0])
    return s


def summarize(scored,cases):
    by={key(s):s for s in scored};ids=sorted(f for p,f in cases if p=='original')
    totals=[];completion=[];differences=[];sets={};truths={}
    for panel,dt in GROUPS:
        def get(f,m,s):return by[panel,f,dt,m,s]
        common=[f for f in ids if all(get(f,m,s)['status']=='success' for m,s in product(METHODS,SETTINGS))]
        tag=panel+'/'+dt;sets[tag]=common
        truths[tag]=dict(n=len(common),n_T2_positive=sum(bool(cases[panel,f]['truth']['T2']) for f in common),
                         truth={e:sum(len(cases[panel,f]['truth'][e]) for f in common) for e in EVENTS})
        for m in METHODS:
            for s in SETTINGS:
                group=[get(f,m,s) for f in ids]
                count=Counter(r['status'] for r in group)
                info=dict(panel=panel,type=dt,method=m,setting=s)
                completion.append(dict(**info,planned=len(group),**{k:count[k] for k in STATUS},
                                       median_attempted_wall=float(np.median([r['wall'] for r in group]))))
                good=[r for r in group if r['status']=='success']
                for scope,rr in [('common36',[get(f,m,s) for f in common]),('arm',good)]:
                    values=aggregate(rr)
                    for name in ('pinv','alpha'):
                        nums=[r[name] for r in rr if r[name] is not None]
                        values[name+'_median']=float(np.median(nums)) if nums else None
                    totals.append(dict(**info,scope=scope,**values))
            for left,right in CONTRASTS:
                ok=[f for f in ids if get(f,m,left)['status']==get(f,m,right)['status']=='success']
                if not ok:continue
                l=[get(f,m,left) for f in ok];r=[get(f,m,right) for f in ok]
                idx=resample(l,np.random.default_rng(305576))
                lv,rv=aggregate(l),aggregate(r)
                lb,rb=samples(l,idx),samples(r,idx)
                for metric in METRICS:
                    if lv[metric] is None or rv[metric] is None:continue
                    delta=lb[metric]-rb[metric]
                    lo,hi=interval(delta)
                    differences.append(dict(panel=panel,type=dt,method=m,added=left,reference=right,n=len(ok),metric=metric,
                        left=lv[metric],right=rv[metric],diff=lv[metric]-rv[metric],ci_low=lo,ci_high=hi,valid_draws=int(np.isfinite(delta).sum())))
    calibration=[]
    for m in METHODS:
        if not m.startswith('aioi'):continue
        for setting in ('I','G4I','R4I'):
            ok=[f for f in ids if all(by[p,f,'dna',m,setting]['status']=='success' for p in ('original','invariant25'))]
            rows=[by['original',f,'dna',m,setting] for f in ok]
            idx=resample(rows,np.random.default_rng(59910))
            a,b=[np.array([by[p,f,'dna',m,setting]['pinv'] for f in ok]) for p in ('original','invariant25')]
            lo,hi=interval(np.median(b[idx],axis=1)-np.median(a[idx],axis=1))
            calibration.append(dict(method=m,setting=setting,n=len(ok),median_zero=float(np.median(a)),median_quarter=float(np.median(b)),
                change=float(np.median(b)-np.median(a)),change_ci_low=lo,change_ci_high=hi,
                mean_abs_error_zero=float(np.mean(np.abs(a))),mean_abs_error_quarter=float(np.mean(np.abs(b-.25))),
                estimates_at_zero_original=int(np.sum(a<1e-8)),estimates_at_zero_quarter=int(np.sum(b<1e-8))))
    dumpcsv(OUT/'invariant-recovery.csv',calibration)
    dumpcsv(OUT/'summary.csv',totals);dumpcsv(OUT/'completion.csv',completion);dumpcsv(OUT/'paired.csv',differences)
    (OUT/'common_families.json').write_text(json.dumps(sets,indent=2)+'\n')
    (OUT/'common_truth.json').write_text(json.dumps(truths,indent=2)+'\n')


def main():
    cases=inputs();raw,proto=inventory(cases);audit_input(cases)
    scored=[description(cases[r['panel'],r['family']],r) for _,r in sorted(raw.items())]
    dumpcsv(OUT/'families.csv.gz',scored)
    jobs=[(r,cases[r['panel'],r['family']],proto['engines']['aioi']['path']) for r in raw.values()
          if r['method'].startswith('GeneRax') and r['type']=='codon' and r['status']=='success']
    with ThreadPoolExecutor(8) as pool: checks=list(pool.map(codon_check,jobs))
    summary={s:dict(n=len(g),maximum_abs_delta=max(abs(c['diff']) for c in g),exceptions=sum(not c['ok'] for c in g))
             for s in SETTINGS if (g:=[c for c in checks if c['setting']==s])}
    (OUT/'likelihood_audit.json').write_text(json.dumps(dict(summary=summary,exceptions=[c for c in checks if not c['ok']]),indent=2)+'\n')
    partial=[(r,cases[r['panel'],r['family']]) for r in raw.values() if r['status']=='partial']
    with ThreadPoolExecutor(8) as pool:
        stops=list(pool.map(partial_stop,partial))
    (OUT/'partial_diagnostics.json').write_text(json.dumps(stops,indent=2)+'\n')
    summarize(scored,cases)
    if not all(c['ok'] for c in checks):raise ValueError('Inspect cross-engine likelihood exceptions.')

if __name__=='__main__':main()
