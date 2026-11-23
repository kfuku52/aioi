"""Audit search keys and report paired comparisons on the locked family panels."""
import csv
from collections import Counter,defaultdict
import gzip
import hashlib
import io
import json
import statistics
import sys
from pathlib import Path
import numpy as np
import dendropy
from dendropy.calculate.treecompare import symmetric_difference
import fit
sys.path.insert(0,str(fit.HERE.parent/'manuscript_confirmation_20261119'))
from analyze import triple

BASE=fit.BASE
OUT=fit.OUT
EXT=OUT/'extended'
ALE='AleRax_DTL'
METHODS=json.loads((BASE/'summary.json').read_text())['methods']+[ALE]
COMPLETE={'success','convergence-flag'}
METRICS=['rf','root','f1','D_f1','L_f1','fpr','direction','wall','cpu','rss']

def read(path):return json.loads(path.read_text())

def unpack(c,r,short):
    row=dict(family=c['family'],panel=c['panel'],generator=c['generator'],regime=c['regime'],method=ALE,
             status=r['status'],source=r.get('source','short'),wall=r['wall'],cpu=r['cpu_completed_stages'],
             rss=(r['rss_completed_stages'] or 0)/2**20,short_status=short['status'])
    if 'diagnostic' in r:
        q=r['diagnostic'];row.update(asdsf=q['asdsf'],min_ess=min(v for x in q['ess'] for v in x.values()))
    if r['status'] not in COMPLETE:return row
    h=r['history']
    assert len(h['index'])==len(h['trees'])==fit.DRAWS
    ns=dendropy.TaxonNamespace()
    kwargs=dict(schema='newick',taxon_namespace=ns,rooting='force-unrooted',preserve_underscores=True)
    expected=dendropy.Tree.get(data=c['true_tree'],**kwargs)
    inferred=dendropy.Tree.get(data=h['tree'],**kwargs)
    labels,_,spl,root=fit.summary(fit.parse(h['tree']))
    taxa,_,ts,tr=fit.summary(fit.parse(c['true_tree']))
    assert labels==taxa==set(c['mapping'])
    rf=symmetric_difference(expected,inferred)
    assert rf==len(ts^spl)
    row.update(rf=rf/(2*(len(taxa)-3)),root=int(tr==root))
    # Independently replay marginal multiplicities as the lower of the two central counts.
    for key in ('T2','D','Lobs'):
        ac={i:Counter(v['events'][key]) for i,v in h['records'].items()}
        signatures={s for v in ac.values() for s in v}
        modal=Counter({s:sorted(ac[i][s] for i in h['index'])[31] for s in signatures})
        assert +modal==Counter(h['events'][key])
        if key in c['truth']:
            for metric,value in zip(('tp','fp','fn'),triple(c['truth'][key],h['events'][key])):
                row[key+'_'+metric]=value
    row['any_T2']=int(bool(h['events']['T2']))
    if c['panel']=='msc':
        pairs=[json.loads(sig)[2:] for sig in h['events']['T2']]
        target=[[c['donor']],[c['recipient']]]
        row['direction']=int(target in pairs)
        row['reverse']=int(target[::-1] in pairs)
    weighted=Counter(h['index'])
    draws={key:item['events']['T2'] for key,item in h['records'].items()}
    counts=np.average([triple(c['truth']['T2'],draws[k]) for k in weighted],axis=0,weights=list(weighted.values()))
    for field,v in zip(('tp','fp','fn'),counts):row['sample_T2_'+field]=float(v)
    row['sample_any_T2']=sum(n for k,n in weighted.items() if draws[k])/fit.DRAWS
    if c['panel']=='msc':
        row['sample_direction']=sum(n for k,n in weighted.items() if any(json.loads(sig)[2:]==target for sig in draws[k]))/fit.DRAWS
    return row

def read_all():
    protocol=read(OUT/'protocol.json')
    assert all(fit.sha(BASE/k)==v for k,v in fit.DIGESTS.items()) and protocol['inputs']==fit.DIGESTS
    short_key=hashlib.sha256(json.dumps(protocol,sort_keys=True).encode()).hexdigest()
    assert protocol['runner']==fit.sha(fit.HERE/'fit.py') and protocol['design']==fit.sha(fit.HERE/'design.md')
    assert all(protocol['scorers'][s]==fit.sha(fit.HERE.parent/'generax'/s) for s in protocol['scorers'])
    cases={c['family']:c for c in map(json.loads,gzip.open(BASE/'inputs.jsonl.gz','rt'))}
    with gzip.open(BASE/'family-metrics.csv.gz','rt') as f:
        rows={}
        for r in csv.DictReader(f):
            key=r['family'],r['method'];assert key not in rows and r['status']=='success'
            for k,s in list(r.items()):
                if k in ('family','method','panel','generator','regime','status'):continue
                r[k]=None if s=='' else int(s=='True') if s in ('True','False') else float(s)
            rows[key]=r
    assert set(rows)=={(f,m) for f in cases for m in METHODS[:-1]}
    files=sorted(OUT.glob('block-*.jsonl.gz'));assert len(files)==50
    short_status=Counter()
    for src in files:
        long=EXT/src.name
        orig=read(src.with_suffix('.receipt.json'));updated=read(long.with_suffix('.receipt.json'))
        assert orig['sha256']==fit.sha(src) and orig['key']==short_key
        assert updated==dict(extension=fit.sha(fit.HERE/'extension.md'),runner=fit.sha(fit.HERE/'extend.py'),
                             short_key=short_key,short_sha256=orig['sha256'],families=orig['families'],sha256=fit.sha(long))
        with gzip.open(src,'rt') as f,gzip.open(long,'rt') as g:
            first=list(map(json.loads,f));last=list(map(json.loads,g))
        assert [x['family'] for x in first]==[x['family'] for x in last]==orig['families']
        for a,b in zip(first,last):
            fam=a['family'];assert (fam,ALE) not in rows
            short_status[a['status']]+=1
            if b['source']=='extended':
                assert a['status']=='convergence-flag' and b['wall']>=a['wall']
                r=b
            else:
                assert a['status']==b['status']!='convergence-flag'
                r=a
            rows[fam,ALE]=unpack(cases[fam],r,a)
    assert set(rows)=={(f,m) for f in cases for m in METHODS}
    return cases,rows,short_status

def f1(x):
    return np.divide(2*x[...,0],2*x[...,0]+x[...,1]+x[...,2],out=np.full(x.shape[:-1],np.nan),where=(2*x[...,0]+x[...,1]+x[...,2])>0)

def summarise(rows,names,bootstrap):
    vals={};samples={}
    for m in METHODS:
        arm=[rows[f,m] for f in names]
        arrays={k:np.array([float(r[k]) for r in arm]) for k in ('rf','root','wall','cpu','rss','any_T2')}
        arrays['fpr']=arrays['any_T2']
        if arm[0].get('direction') is not None: arrays['direction']=np.array([r['direction'] for r in arm],dtype=float)
        v={k:float(np.median(arrays[k]) if k in ('wall','cpu','rss') else np.mean(arrays[k])) for k in arrays}
        n={}
        if bootstrap is not None:
            for k in ('rf','fpr','direction'):
                if k in arrays:n[k]=arrays[k][bootstrap].mean(1)
        for k,metric in [('T2','f1'),('D','D_f1'),('Lobs','L_f1')]:
            if arm[0].get(k+'_tp') is None:continue
            counts=np.array([[r[k+'_'+a] for a in ('tp','fp','fn')] for r in arm],dtype=int)
            total=counts.sum(0);v[k+'_counts']=total.tolist()
            value=float(f1(total));v[metric]=None if not np.isfinite(value) else value
            if bootstrap is not None and metric=='f1':
                totals=np.stack([counts[:,i][bootstrap].sum(1) for i in range(3)],axis=1)
                n[metric]=f1(totals)
        vals[m]=v;samples[m]=n
        if m==ALE:
            total=np.array([[r['sample_T2_'+f] for f in ('tp','fp','fn')] for r in arm]).sum(0)
            v['sample_f1']=float(f1(total)) if total.sum() else None
            v['sample_fpr']=statistics.mean(r['sample_any_T2'] for r in arm)
            if 'sample_direction' in arm[0]:v['sample_direction']=statistics.mean(r['sample_direction'] for r in arm)
    delta={}
    for k in samples[ALE]:
        left=vals[ALE][k];right=vals['aioi_DTLX'][k]
        if left is None or right is None:continue
        vec=samples[ALE][k]-samples['aioi_DTLX'][k];vec=vec[np.isfinite(vec)]
        if len(vec):delta[k]=[left-right,*np.quantile(vec,[.025,.975]).tolist()]
    return dict(n=len(names),methods=vals,paired=delta)

def main():
    cases,rows,short=read_all()
    flat=[rows[f,ALE] for f in sorted(cases)]
    fields=list(dict.fromkeys(k for r in flat for k in r))
    with gzip.GzipFile(OUT/'family-metrics.csv.gz','wb',mtime=0) as compressed, io.TextIOWrapper(compressed,encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fields);w.writeheader();w.writerows(flat)
    result={'short':dict(short),'methods':METHODS,'expected':len(cases),'status':dict(Counter(r['status'] for r in flat)),
            'extended':dict(Counter(r['status'] for r in flat if r['source']=='extended')),'groups':{}}
    rng=np.random.default_rng(2026111920)
    groups=defaultdict(list)
    for f,c in sorted(cases.items()):
        groups[c['panel']].append(f)
        groups[c['panel']+'/'+c['regime'] if c['panel']=='msc' else 'main/'+c['generator']].append(f)
        groups[c['panel']+'/'+c['generator']+'/'+c['regime']].append(f)
    for g,names in groups.items():
        data=result['groups'][g]={'planned':len(names),'status':dict(Counter(rows[f,ALE]['status'] for f in names))}
        for lab,allowed in [('qualified',{'success'}),('complete',COMPLETE)]:
            take=[f for f in names if rows[f,ALE]['status'] in allowed]
            if not take:data[lab]=dict(n=0);continue
            bootstrap=None
            if g in ('main','msc','msc/vertical','msc/transfer'):
                strata=defaultdict(list)
                for i,f in enumerate(take):strata[cases[f]['generator'],cases[f]['regime']].append(i)
                bootstrap=np.concatenate([rng.choice(s,(10000,len(s))) for s in strata.values()],axis=1)
            data[lab]=summarise(rows,take,bootstrap)
    (OUT/'summary.json').write_text(json.dumps(result,allow_nan=False,indent=2)+'\n')
    print(result['short'],result['status'],result['extended'])
if __name__=='__main__': main()
