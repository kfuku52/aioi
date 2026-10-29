"""Complete DTLX inference pairs on metadata-selected, archived inputs."""
import argparse
from collections import Counter
import copy
import json
import math
import os
from pathlib import Path
import statistics
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
import fair_compare as f

def signature(folder):
    result={};resources={}
    required={'aioi.run.json','aioi.diagnostics.json','aioi.gene_tree.nwk','aioi.search.jsonl','aioi.species_quality.used.tsv'}
    files={p.name:p for p in folder.glob('aioi.*') if p.is_file()}
    if not required.issubset(files): raise ValueError('Missing output inventory')
    for name,path in files.items():
        if name.endswith('.json'):
            doc=f.read(path);doc.pop('arguments',None)
            runtime=doc.get('runtime',{});runtime.pop('seconds',None);runtime.pop('peak_rss_bytes',None)
            params=doc.get('parameter_diagnostics',{})
            if 'DTL_rate_cache_peak_accounted_bytes' in params:
                resources[name]=params.pop('DTL_rate_cache_peak_accounted_bytes')
            result[name]=f.digest(doc)
        else: result[name]=f.sha(path)
    return result,resources

def main():
    assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
    p=argparse.ArgumentParser();p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--directory',type=Path,required=True);p.add_argument('--repeats',type=int,default=7)
    p.add_argument('--profile',action='store_true');o=p.parse_args()
    out=o.directory.resolve();out.mkdir(parents=True,exist_ok=False)
    data=f.datasets(f.read(ROOT/'benchmarks/generax/fair_suite.json'))
    # Fixed before candidate inference: first identifiers at each generating regime/size.
    ids=['pure-00-eta0.3-n100','pure-01-eta0.3-n100','dtlx-00-eta0.3-n100',
         'dtlx-01-eta0.3-n100','msc-00-etaNone-n100','msc-01-etaNone-n100']
    # Actual archived identifiers use eta0.3; reject rather than substitute by accuracy.
    cells=[]
    for id in ids:
        matches=[d for d in data if d.get('original_id')==id and d['id'].startswith('inside:')]
        if len(matches)!=1: raise ValueError('Missing registered identifier: '+id)
        cells.append(matches[0])
    binaries={'baseline':ROOT/'build-dtlx-speed-baseline-20261027/aioi','candidate':o.candidate.resolve()}
    engines={v:f.engine(b) for v,b in binaries.items()}
    hashes={d['id']:{k:f.sha(Path(v)) for k,v in d['paths'].items()} for d in cells}
    protocol=dict(cells=cells,engines=engines,input_sha256=hashes,host=f.host(),
        repeats=o.repeats,warmups=1,timeout_seconds=120,model='DTLX',parameter_mode='ml',
        root_search='all',root_support='off',topology_moves='spr',spr_radius=5,candidate_refinements=24,
        max_rounds=100,max_evaluations=500000,seed=0,threads=1,
        exact_exclusions=['arguments','runtime.seconds','runtime.peak_rss_bytes',
                          'parameter_diagnostics.DTL_rate_cache_peak_accounted_bytes'],
        gates=dict(wall_geometric_mean_max=.97,per_cell_median_max=1.05,rss_median_max=1.10),
        script_sha256=f.sha(Path(__file__)),scope='Known performance fixtures, not a new accuracy cohort')
    f.dump(out/'protocol.json',protocol)
    rows=[];pairs=[]
    for i,cell in enumerate(cells):
        for rep in range(o.repeats+1):
            order=list(binaries) if (i+rep)%2==0 else list(reversed(binaries))
            for variant in order: rows.append(dict(cell=cell['id'],variant=variant,repeat=rep,warmup=rep==0,status='not-run'))
    f.dump(out/'attempts.json',rows)
    for i,cell in enumerate(cells):
        for rep in range(o.repeats+1):
            chosen=[r for r in rows if r['cell']==cell['id'] and r['repeat']==rep]
            for row in chosen:
                folder=out/'runs'/f'{i:02d}-{rep}-{row["variant"]}'
                paths=cell['paths']
                args=[str(binaries[row['variant']]),'infer','--species-tree',paths['species'],'--gene-tree',paths['initial'],
                    '--alignment',paths['alignment'],'--mapping',paths['mapping'],'--datatype','dna','--model','JC',
                    '--reconciliation','DTLX','--x-rate','auto','--parameter-mode','ml','--root-search','all',
                    '--root-support','off','--topology-moves','spr','--spr-radius','5','--candidate-refinements','24',
                    '--max-rounds','100','--max-evaluations','500000','--threads','1','--seed','0','--prefix',str(folder/'aioi')]
                if o.profile: args+=['--profile-timing',str(folder/'timing.json')]
                row.update(command=args,status='running');f.dump(out/'attempts.json',rows)
                try:
                    row['measurement']=f.execute(args,folder,time.perf_counter()+120);row['status']=row['measurement']['status']
                    if row['status'] in {'success','partial'}:
                        row['signature'],row['resource_accounting']=signature(folder)
                        row['evaluations']=f.read(folder/'aioi.run.json')['search']['evaluations']
                    row['inventory']=f.inventory(folder)
                except Exception as error: row.update(status='failed',error=repr(error))
                f.dump(out/'attempts.json',rows)
            by={r['variant']:r for r in chosen}
            pair=dict(cell=cell['id'],repeat=rep,warmup=rep==0,statuses={v:r['status'] for v,r in by.items()})
            pair['exact']=all(r['status'] in {'success','partial'} for r in chosen) and by['baseline']['signature']==by['candidate']['signature']
            if pair['exact']:
                for field in ['wall_seconds','cpu_seconds','process_peak_rss_bytes']:
                    a,b=[by[v]['measurement'][field] for v in ['baseline','candidate']]
                    pair[field+'_ratio']=b/a if a and b else None
            pairs.append(pair);f.dump(out/'pairs.json',pairs);print(json.dumps(pair),flush=True)
    summary=dict(planned=len(rows),statuses=dict(Counter(r['status'] for r in rows)),cells={})
    logs=[]
    for cell in cells:
        chosen=[r for r in pairs if r['cell']==cell['id'] and not r['warmup']]
        entry=dict(pairs=len(chosen),exact=sum(r['exact'] for r in chosen))
        if chosen and all(r['exact'] for r in chosen):
            for field in ['wall_seconds_ratio','cpu_seconds_ratio','process_peak_rss_bytes_ratio']:
                entry[field]=statistics.median([r[field] for r in chosen if r[field] is not None])
            logs.append(statistics.mean(math.log(r['wall_seconds_ratio']) for r in chosen))
        summary['cells'][cell['id']]=entry
    if len(logs)==len(cells):summary['wall_geomean_ratio']=math.exp(statistics.mean(logs))
    f.dump(out/'summary.json',summary)
    assert all(r['exact'] for r in pairs),'Unequal/incomplete pairs retained'
    assert all(f.engine(b)==engines[v] for v,b in binaries.items())
    assert f.sha(Path(__file__))==protocol['script_sha256']

if __name__=='__main__':main()
