"""Whole-command DTL/DTLX comparisons with fixed scientific equality rules."""
import argparse
from collections import Counter
import copy
import math
import os
from pathlib import Path
import statistics
import sys
import time
from study import ROOT,OUT,HERE,f

def signature(folder):
    result={};resources={}
    required={'aioi.run.json','aioi.diagnostics.json','aioi.gene_tree.nwk','aioi.search.jsonl','aioi.species_quality.used.tsv'}
    files={p.name:p for p in folder.glob('aioi.*') if p.is_file()}
    assert required.issubset(files),'Missing scientific output inventory'
    for name,path in files.items():
        if not name.endswith('.json'):
            result[name]=f.sha(path);continue
        doc=f.read(path)
        for key in ['arguments','git_commit']:doc.pop(key,None)
        runtime=doc.get('runtime',{})
        for key in ['seconds','peak_rss_bytes']:runtime.pop(key,None)
        solver=doc.get('solver',{})
        for key in ['current_parameter_generation_solves','current_parameter_generation_cache','root_directional_cache']:
            if key in solver:resources[name+'.solver.'+key]=solver.pop(key)
        params=doc.get('parameter_diagnostics',{})
        for key in list(params):
            if (key.startswith('DTL_') and 'cache' in key) or key in [
                    'DTL_backend_builds','DTL_backend_reuses','DTL_rate_score_reuses',
                    'DTL_rate_backend_hits','DTL_rate_score_entry_limit']:
                resources[name+'.parameter_diagnostics.'+key]=params.pop(key)
        doc.get('search',{}).pop('cache',None)
        result[name]=f.digest(doc)
        f.dump(folder/(name+'.normalized'),doc)
    return result,resources

def summarize(rows,variants,cells):
    pairs=[];by={(r['cell'],r['method'],r['repeat'],r['variant']):r for r in rows}
    for row in rows:
        if row['variant']=='baseline':continue
        base=by.get((row['cell'],row['method'],row['repeat'],'baseline'))
        if not base:continue
        exact=base.get('signature')==row.get('signature') and 'signature' in base
        pair=dict(cell=row['cell'],method=row['method'],variant=row['variant'],repeat=row['repeat'],warmup=row['warmup'],
                  exact=exact,complete=base['status']==row['status']=='success',
                  statuses=[base['status'],row['status']])
        if exact and pair['complete']:
            for field in ['wall_seconds','cpu_seconds','process_peak_rss_bytes']:
                a=base['measurement'].get(field);b=row['measurement'].get(field)
                pair[field+'_ratio']=b/a if a and b else None
        pairs.append(pair)
    summary=dict(planned=len(rows),statuses=dict(Counter(r['status'] for r in rows)),variants={})
    for variant in variants:
        if variant=='baseline':continue
        summary['variants'][variant]={}
        for method in ['DTL','DTLX']:
            picked=[p for p in pairs if p['variant']==variant and p['method']==method and not p['warmup']]
            values={};logs=[];rss=[]
            for cell in cells:
                group=[p for p in picked if p['cell']==cell['id']]
                entry=dict(planned=len(group),exact=sum(p['exact'] for p in group),complete=sum(p['complete'] for p in group))
                if group and all(p['exact'] and p['complete'] for p in group):
                    entry.update(wall_ratio=statistics.median(p['wall_seconds_ratio'] for p in group),
                                 rss_ratio=statistics.median(p['process_peak_rss_bytes_ratio'] for p in group))
                    logs.append(statistics.mean(math.log(p['wall_seconds_ratio']) for p in group));rss.append(entry['rss_ratio'])
                values[cell['id']]=entry
            result=dict(pairs=len(picked),exact=sum(p['exact'] for p in picked),complete=sum(p['complete'] for p in picked),cells=values)
            if len(logs)==len(cells):
                result.update(wall_geomean_ratio=math.exp(statistics.mean(logs)),max_cell_wall_ratio=max(x['wall_ratio'] for x in values.values()),max_cell_rss_ratio=max(rss))
                result['passes']=result['wall_geomean_ratio']<=.97 and result['max_cell_wall_ratio']<=1.05 and result['max_cell_rss_ratio']<=1.15
            else:result['passes']=False
            summary['variants'][variant][method]=result
    return pairs,summary

def main():
    assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
    p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);p.add_argument('--variants',nargs='+',default=['baseline','eta','rate','capacity','combined']);p.add_argument('--repeats',type=int,default=3);p.add_argument('--profile',action='store_true');p.add_argument('--large',action='store_true');o=p.parse_args()
    out=o.directory.resolve();out.mkdir(parents=True,exist_ok=False);registration=f.read(OUT/'registration.json');cells=registration['cells']
    if o.large:cells=[d for d in cells if d['species']>=50]
    assert 'baseline' in o.variants
    binaries={v:(ROOT/'build-dp-reuse-cache-baseline-20261027/aioi' if registration['configs'][v]['source']=='baseline' else OUT/'engines'/registration['configs'][v]['source']/'aioi') for v in o.variants}
    engines={v:f.engine(b) for v,b in binaries.items()}
    f.dump(out/'protocol.json',dict(registration=registration,cells=cells,variants=o.variants,repeats=o.repeats,profile=o.profile,
                                  engines=engines,scripts={str(q):f.sha(q) for q in [Path(__file__),HERE/'study.py']}))
    for d in cells:
        assert {k:f.sha(Path(v)) for k,v in d['paths'].items()}==registration['inputs'][d['id']]
    rows=[]
    for i,d in enumerate(cells):
        for method in ['DTL','DTLX']:
            for rep in range(o.repeats+1):
                order=o.variants[(i+rep)%len(o.variants):]+o.variants[:(i+rep)%len(o.variants)]
                if (i+rep)%2:order=list(reversed(order))
                for variant in order:rows.append(dict(cell=d['id'],method=method,variant=variant,repeat=rep,warmup=rep==0,status='not-run'))
    f.dump(out/'attempts.json',rows);lookup={d['id']:d for d in cells}
    for number,row in enumerate(rows):
        d=lookup[row['cell']];paths=d['paths'];config=registration['configs'][row['variant']]
        folder=out/'runs'/f'{number:04d}-{row["variant"]}-{row["method"]}'
        args=[str(binaries[row['variant']]),'infer','--species-tree',paths['species'],'--gene-tree',paths['initial'],
              '--alignment',paths['alignment'],'--mapping',paths['mapping'],'--datatype','dna','--model','JC',
              '--reconciliation',row['method'],'--parameter-mode','ml','--root-search','all','--root-support','off',
              '--topology-moves','spr','--spr-radius','5','--candidate-refinements','24','--max-rounds','100',
              '--max-evaluations','1000000000','--threads','1','--seed','0',
              '--root-cache-mib',str(config['root_mib']),'--inside-cache-mib',str(config['inside_mib']),
              '--prefix',str(folder/'aioi')]
        if row['method']=='DTLX':args+=['--x-rate','auto']
        if o.profile:args+=['--profile-timing',str(folder/'timing.json')]
        row.update(command=args,status='running');f.dump(out/'attempts.json',rows)
        try:
            row['measurement']=f.execute(args,folder,time.perf_counter()+registration['deadline_seconds']);row['status']=row['measurement']['status']
            if row['status'] in ['success','partial']:
                row['signature'],row['resources']=signature(folder)
                run=f.read(folder/'aioi.run.json');row['search']=run['search'];row['scores']=run['scores']
            row['inventory']=f.inventory(folder)
        except Exception as error:row.update(status='failed',error=repr(error))
        f.dump(out/'attempts.json',rows)
        print(number+1,'/',len(rows),row['cell'],row['method'],row['variant'],row['status'],flush=True)
    pairs,summary=summarize(rows,o.variants,cells);f.dump(out/'pairs.json',pairs);f.dump(out/'summary.json',summary)
    assert all(f.engine(b)==engines[v] for v,b in binaries.items()),'Engine changed during timing'
    print({v:{m:round(x.get('wall_geomean_ratio',0),4) for m,x in vv.items()} for v,vv in summary['variants'].items()},flush=True)

if __name__=='__main__':main()
