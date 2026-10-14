"""Supplementary matched1997-root test of large eta=.3 LRU/cache path.

Same frozen1000/1000 modulo7 data and binaries as the full-ML study. This is fixed
rate/eta, branch-off correctness/timing evidence, never an all-parameter ML claim.
Run serially after other timing, then preserve an exact inventory.
"""
import json, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
from fair_compare import read,dump,sha,execute
from ml_gradient_study import frozen,BINARIES
EXE={m:BINARIES[m] for m in ['baseline','fast']}
from final_aggregation_agreement import agreement,numeric_agreement
BASE=ROOT/'benchmarks/results/ml-gradient-heldout'
OUT=ROOT/'benchmarks/results/ml-gradient-root-agreement'
frozen(BASE);assert not OUT.exists();OUT.mkdir(parents=True)
rates=OUT/'rates.json';dump(rates,dict(duplication=.02,transfer=.01,loss=.3))
dump(OUT/'protocol.json',dict(scope=__doc__,parent_protocol_sha256=sha(BASE/'protocol.json'),
    source_sha256=sha(Path(__file__)),rates_sha256=sha(rates),eta=.3,root_candidates=1997,
    counted_evaluations=1999,wall_seconds=60.,repetitions=3,
    policy='Same full root order, objective thresholds, verifier; one fixed-topology/quality/mapping with3 alignment seeds; no outcome selection or timing reuse.'))
(OUT/'analysis-source.py').write_bytes(Path(__file__).read_bytes())
rows=[];checks=[]
for i,d in enumerate(read(BASE/'large-cases.json')):
    source=Path(d['directory']);pair=[]
    for m in (['baseline','fast'] if i%2==0 else ['fast','baseline']):
        folder=OUT/d['id']/m
        args=[str(EXE[m]),'infer','--species-tree',str(source/'species.nwk'),'--gene-tree',str(source/'gene.nwk'),
              '--alignment',str(source/'alignment.fasta'),'--mapping',str(source/'mapping.tsv'),
              '--species-quality',str(source/'quality.tsv'),'--datatype','dna','--model','JC','--reconciliation','DTLX',
              '--dtl-parameters',str(rates),'--parameter-mode','fixed','--x-rate','fixed:0.3',
              '--branch-optimization','off','--root-search','all','--root-support','off','--topology-moves','nni',
              '--candidate-refinements','1','--max-evaluations','1998','--max-rounds','1','--threads','1','--prefix',str(folder/'aioi')]
        r=execute(args,folder,time.perf_counter()+60);r.update(method=m,dataset=d['id'],returned_verified=False)
        if r['exit_code'] in [0,6] and r['finished_before_deadline']:
            v=read(folder/'aioi.run.json');assert v['search']['root_candidates']==1997
            assert v['search']['evaluations']+v['search']['final_verification_evaluations']==1999
            assert v['search']['branch_updates']==0 and v['search']['final_verification_evaluations']==1
            r['returned_verified']=v['scores']['feasible'];r['scores']=v['scores']
        dump(folder/'result.json',r);rows.append(r);pair.append(r);dump(OUT/'results.json',rows)
        print(dict(dataset=d['id'],method=m,status=r['status'],seconds=r['wall_seconds'],rss=r['process_peak_rss_bytes']),flush=True)
    pair.sort(key=lambda r:0 if r['method']=='baseline' else 1)
    q=dict(dataset=d['id'],both_returned=all(r['returned_verified'] for r in pair))
    if q['both_returned']:
        a,b=[read(Path(r['folder'])/'aioi.run.json') for r in pair];q['score_difference']=agreement(a,b)
        assert (Path(pair[0]['folder'])/'aioi.gene_tree.nwk').read_bytes()==(Path(pair[1]['folder'])/'aioi.gene_tree.nwk').read_bytes()
        numeric_agreement([json.loads(x) for x in (Path(pair[0]['folder'])/'aioi.search.jsonl').read_text().splitlines()],
                          [json.loads(x) for x in (Path(pair[1]['folder'])/'aioi.search.jsonl').read_text().splitlines()])
    checks.append(q)
frozen(BASE);dump(OUT/'agreement.json',checks)
dump(OUT/'inventory.json',{str(p.relative_to(OUT)):sha(p) for p in OUT.rglob('*') if p.is_file() and p.name!='inventory.json'})
