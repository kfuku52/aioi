"""Post-study fixed-rate root prefix; branch optimization disabled on both engines.

Added because the planned32-trial CLI scale runs spent their allowance before
root search. Outcomes/truth never select the supplementary prefix or settings.
Run alone after all previous audits/profiles/timing have finished.
"""
import collections, hashlib, json, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'benchmarks/generax'))
from inside_reuse_study import EXE,execute,frozen,read,dump,scientific_diagnostics
base=Path(sys.argv[1]).resolve();protocol=frozen(base)
settings=dict(reason='All returned planned32-trial scale runs had root_candidates=0; assess root-only prefix with common branch-off setting, no outcome/truth-based selection.',species=[8,50,1000],genes=1000,shape='balanced',parameter_mode='fixed',eta=.3,rates=[.02,.01,.3],search_cap=32,watchdog=60,root_search='all',root_support='off',topology_moves='nni',branch_optimization='off',threads=1)
selfpath=Path(__file__).resolve();meta=dict(design=settings,helper_sha256=hashlib.sha256(selfpath.read_bytes()).hexdigest(),base_protocol_sha256=hashlib.sha256((base/'protocol.json').read_bytes()).hexdigest())
pp=base/'root-only-protocol.json'
if pp.exists():assert read(pp)==meta
else:dump(pp,meta)
rows=[]
for i,ns in enumerate(settings['species']):
    d=base/'data'/f'scale-s{ns}-g1000-balanced'
    for method in (['baseline','reuse'] if i%2==0 else ['reuse','baseline']):
        folder=base/'root-only'/f's{ns}-g1000'/method
        if (folder/'result.json').exists():r=read(folder/'result.json')
        else:
            args=[str(EXE[method]),'infer','--species-tree',str(d/'species.nwk'),'--gene-tree',str(d/'gene.nwk'),'--mapping',str(d/'mapping.tsv'),'--alignment',str(d/'alignment.fasta'),'--species-quality',str(d/'quality.tsv'),'--datatype','dna','--model','JC','--reconciliation','DTLX','--dtl-parameters',str(d/'rates.json'),'--parameter-mode','fixed','--x-rate','fixed:0.3','--branch-optimization','off','--root-search','all','--root-support','off','--topology-moves','nni','--candidate-refinements','1','--max-evaluations','32','--max-rounds','1','--threads','1','--prefix',str(folder/'aioi')]
            r=execute(args,folder,time.perf_counter()+60);r.update(species=ns,genes=1000,method=method)
            if r['exit_code'] in [0,6]:
                a=read(folder/'aioi.run.json');assert a['parameter_diagnostics'] is None and a['search']['evaluations']<=32 and a['search']['branch_updates']==0
                r.update(total_counted=a['search']['evaluations']+1,eta=a['model']['eta'],scores=a['scores'],search=a['search'])
            dump(folder/'result.json',r)
        rows.append(r);dump(base/'root-only-results.json',rows);print(json.dumps(dict(species=ns,method=method,status=r['status'],seconds=r['wall_seconds'],RSS=r['process_peak_rss_bytes'])),flush=True)
g=collections.defaultdict(dict)
for r in rows:g[r['species']][r['method']]=r
summary=[]
for ns,pair in g.items():
    item=dict(species=ns,status={m:r['status'] for m,r in pair.items()},wall_seconds={m:r['wall_seconds'] for m,r in pair.items()},process_peak_RSS={m:r['process_peak_rss_bytes'] for m,r in pair.items()})
    if all(r['exit_code'] in [0,6] for r in pair.values()):
        a,b=[read(Path(pair[m]['folder'])/'aioi.run.json') for m in ['baseline','reuse']]
        for k in ['model','scores','search','outputs','seed_diagnostics','dtlx_initialization']:assert a[k]==b[k],(ns,k)
        for suffix in ['gene_tree.nwk','search.jsonl']:assert (Path(pair['baseline']['folder'])/('aioi.'+suffix)).read_bytes()==(Path(pair['reuse']['folder'])/('aioi.'+suffix)).read_bytes()
        assert a['search']['root_candidates']>0
        item.update(exact_state=True,search=a['search'],scores=a['scores'])
    summary.append(item)
dump(base/'root-only-analysis.json',summary);frozen(base)
