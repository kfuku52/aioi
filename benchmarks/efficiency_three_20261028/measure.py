"""Fresh serial measurements; preserve censored and unsuccessful attempts."""
import argparse
import collections
import hashlib
import json
import math
import os
import statistics
import sys
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
DATA=Path('/opt/benchmark/user/repos/aioi')
OUT=DATA/'benchmarks/results/efficiency-three-20261028'
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
import fair_compare as f

def normalize(value):
    if isinstance(value,dict):return {k:normalize(v) for k,v in value.items() if k!='software_version'}
    if isinstance(value,list):return list(map(normalize,value))
    return value

def signature(folder):
    result={};metadata={}
    for path in sorted(folder.glob('aioi.*')):
        if path.suffix=='.json':
            doc=f.read(path)
            for key in ['arguments','git_commit','memory']:
                if key in doc:metadata[path.name+'.'+key]=doc.pop(key)
            for key in ['seconds','peak_rss_bytes','backend']:
                if key in doc.get('runtime',{}):metadata[path.name+'.runtime.'+key]=doc['runtime'].pop(key)
            for key in ['current_parameter_generation_solves','current_parameter_generation_cache','root_directional_cache']:
                if key in doc.get('solver',{}):metadata[path.name+'.solver.'+key]=doc['solver'].pop(key)
            for key in list(doc.get('parameter_diagnostics') or {}):
                if (key.startswith('DTL_') and 'cache' in key) or key in ['DTL_backend_builds','DTL_backend_reuses','DTL_rate_score_reuses','DTL_rate_backend_hits','DTL_rate_score_entry_limit']:
                    metadata[path.name+'.parameters.'+key]=doc['parameter_diagnostics'].pop(key)
            result[path.name]=f.digest(normalize(doc))
        elif path.suffix=='.jsonl':result[path.name]=f.digest([normalize(json.loads(line)) for line in path.read_text().splitlines()])
        else:result[path.name]=f.sha(path)
    assert {'aioi.run.json','aioi.diagnostics.json','aioi.gene_tree.nwk','aioi.search.jsonl','aioi.species_quality.used.tsv'}.issubset(result)
    return result,metadata

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--panel',choices=['complete','legacy-aa','dna50','scale','prefix','large-sequence'],required=True);p.add_argument('--epoch',default='v1');p.add_argument('--variants',nargs='+',default=['baseline','stream','means','adaptive']);p.add_argument('--cell');p.add_argument('--profile',action='store_true');o=p.parse_args()
    assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
    protocol=f.read(OUT/'protocol.json')
    if o.panel=='dna50':
        saved=f.read(ROOT/'benchmarks/memory_budget_audit_20261027/suite.json')['known_DNA']['cells']
        cell=next(c for c in saved if c['species']==50 and c['genes']==100)
        cell.update(memory_limit='128MiB',paths={k:str(DATA/v) for k,v in cell['paths'].items()})
        cells=[cell];warmup=1;repeats=3;ceiling=120
    elif o.panel=='legacy-aa':
        cell=f.read(ROOT/'benchmarks/memory_budget_audit_20261027/suite.json')['cells'][0]
        cell.update(id='legacy-'+cell['id'],memory_limit='48MiB',paths={k:str(DATA/v) for k,v in cell['paths'].items()})
        cells=[cell];warmup=1;repeats=3;ceiling=180
    elif o.panel=='complete':cells=protocol['cells'][:1];warmup=1;repeats=3;ceiling=180
    elif o.panel=='scale':cells=protocol['cells'][1:5];warmup=0;repeats=1;ceiling=120
    elif o.panel=='prefix':cells=protocol['cells'][1:];warmup=0;repeats=3;ceiling=180
    else:cells=protocol['cells'][-1:];warmup=0;repeats=2;ceiling=180
    if o.cell:cells=[c for c in cells if c['id']==o.cell];assert cells
    if o.profile:warmup=0;repeats=1
    folder=OUT/(('profile-' if o.profile else 'timing-')+o.panel+('-'+o.cell if o.cell else '')+'-'+o.epoch)
    folder.mkdir(parents=True,exist_ok=False)
    engine_paths=f.read(OUT/'engine-paths.json') if (OUT/'engine-paths.json').exists() else {v:str(OUT/'build-'/v/'aioi') for v in o.variants}
    engines={v:f.engine(Path(engine_paths[v])) for v in o.variants}
    f.dump(folder/'protocol.json',dict(experiment=protocol,selected_cells=cells,panel=o.panel,engines=engines,host=f.host(),warmup=warmup,repeats=repeats,ceiling_seconds=ceiling,profile=o.profile,measurement_script_sha256=f.sha(Path(__file__))))
    methods=['none'] if o.panel=='large-sequence' else ['DTL','DTLX']
    rows=[]
    for ci,cell in enumerate(cells):
        for method in methods:
            for repeat in range(warmup+repeats):
                order=o.variants[repeat%len(o.variants):]+o.variants[:repeat%len(o.variants)]
                if (ci+repeat)%2:order=list(reversed(order))
                for v in order:rows.append(dict(cell=cell['id'],method=method,repeat=repeat,warmup=repeat<warmup,variant=v,status='not-run'))
    f.dump(folder/'attempts.json',rows)
    for number,row in enumerate(rows):
        cell=next(c for c in cells if c['id']==row['cell'])
        assert {k:f.sha(v) for k,v in cell['paths'].items()}==cell['sha256']
        paths=cell['paths'];run=folder/'runs'/f'{number:04d}-{row["variant"]}-{row["method"]}'
        fixed=o.panel in ['prefix','large-sequence']
        datatype,model=('dna','JC') if o.panel=='dna50' else ('aa','LG+G4+I')
        command=[engines[row['variant']]['path'],'evaluate' if o.panel=='large-sequence' else 'infer','--species-tree',paths['species'],'--gene-tree',paths['initial'],'--alignment',paths['alignment'],'--mapping',paths['mapping'],'--datatype',datatype,'--model',model,'--reconciliation',row['method'],'--root-support','off','--prefix',str(run/'aioi'),'--memory-limit',cell['memory_limit'],'--parameter-mode','fixed' if fixed else 'ml','--root-search','fixed' if fixed else 'all']
        if o.panel!='large-sequence':
            command+=['--topology-moves','spr','--spr-radius','5','--candidate-refinements','24','--max-rounds','1' if fixed else '100','--max-evaluations','40' if fixed else '1000000000' if o.panel=='dna50' else '500000','--threads','1','--seed','0']
            if row['method']=='DTLX':command+=['--x-rate','fixed:0.3' if fixed else 'auto']
            if fixed:
                rates=folder/'rates.json'
                if not rates.exists():f.dump(rates,dict(duplication=.1,transfer=.04,loss=.2))
                command+=['--dtl-parameters',str(rates)]
        if o.profile:command+=['--profile-timing',str(run/'profile.json')]
        row.update(command=command,status='running');f.dump(folder/'attempts.json',rows)
        try:
            row['measurement']=f.execute(command,run,time.perf_counter()+ceiling)
            row['status']=row['measurement']['status']
            if row['status'] in ['success','partial']:
                row['signature'],row['metadata']=signature(run)
                doc=f.read(run/'aioi.run.json');row['scores']=doc['scores'];row['search']=doc['search'];row['memory']=doc.get('memory')
                row['budget_peak_ok']=bool(row['memory']) and row['measurement']['process_peak_rss_bytes']<=row['memory']['limit_bytes']
                if not row['budget_peak_ok']:row['error']='External process peak exceeds requested memory limit'
            row['inventory']=f.inventory(run)
        except Exception as error:
            row.update(status='failed',error=repr(error));row['inventory']=f.inventory(run)
        f.dump(folder/'attempts.json',rows)
        print(o.panel,number+1,'/',len(rows),row['cell'],row['method'],row['variant'],row['status'],flush=True)
    pairs=[]
    for row in rows:
        if row['variant']=='baseline':continue
        before=next(r for r in rows if all(r[k]==row[k] for k in ['cell','method','repeat']) and r['variant']=='baseline')
        returned='signature' in before and 'signature' in row
        pair=dict(cell=row['cell'],method=row['method'],repeat=row['repeat'],warmup=row['warmup'],variant=row['variant'],statuses=[before['status'],row['status']],returned_pair=returned,exact=returned and row['signature']==before['signature'],complete=before['status']==row['status']=='success')
        if pair['exact']:
            pair.update(wall_ratio=row['measurement']['wall_seconds']/before['measurement']['wall_seconds'],rss_ratio=row['measurement']['process_peak_rss_bytes']/before['measurement']['process_peak_rss_bytes'])
        pairs.append(pair)
    f.dump(folder/'pairs.json',pairs)
    f.dump(folder/'summary.json',dict(planned=len(rows),statuses=dict(collections.Counter(r['status'] for r in rows)),returned_pairs=sum(p['returned_pair'] for p in pairs),exact_pairs=sum(p['exact'] for p in pairs),complete_pairs=sum(p['complete'] for p in pairs)))
    assert all(not p['returned_pair'] or p['exact'] for p in pairs),'Scientific mismatch; all artifacts preserved'
    assert not any(r['status'] in ['failed','not-run','running'] for r in rows),'Failed attempts preserved'
    assert all(r.get('budget_peak_ok',True) for r in rows)
    assert engines=={v:f.engine(Path(engine_paths[v])) for v in o.variants}
