"""Frozen precision-preserving cache study and explicit analytic-ML experiment."""
import argparse, collections, json, statistics, subprocess, tarfile, time
from pathlib import Path
from fair_compare import ROOT, ENV, read, dump, sha, host, engine, execute
from recipient_nni_study import generate, state
from recipient_nni_fresh import generate_dl
from recipient_nni_returns import modulo7

BINARIES={'baseline':ROOT/'build-tree-transfer/aioi','fast':ROOT/'build-ml-gradient/aioi',
          'analytic':ROOT/'build-ml-gradient/aioi'}

def setup(base):
    assert not base.exists();base.mkdir(parents=True)
    design=dict(seed=2026122401,pure_families=4,DTLX_families=8,MSC_controls=4,
                eta=[0,.15,.3,.6],sites=[100,500],total_cap=500000,wall_seconds=60.,large_cap=5000000,
                large_equal_cap=60000,large_replicates=3)
    files=[ROOT/n for n in ['AGENTS.md','AIOI_SPEC.md','CODEX_PROMPT.md','CMakeLists.txt','dependencies.lock.json']]
    for folder in ['src','include','cmake','tests','schemas','benchmarks/generax']:
        files += [p for p in (ROOT/folder).rglob('*') if p.is_file() and p.suffix in ['.cpp','.hpp','.cmake','.py','.json'] and 'results' not in p.parts]
    files += list((ROOT/'benchmarks').glob('*.cpp'))
    files=sorted(set(files));originals=[p for p in (ROOT/'aioi_codex_spec_v0.3.0').rglob('*') if p.is_file()]+[ROOT/'aioi_codex_spec_v0.3.0.zip']
    engines={m:engine(p) for m,p in BINARIES.items()}
    binaries=set(BINARIES.values())|{ROOT/'build-ml-gradient/aioi_timing_benchmark',ROOT/'build-ml-gradient/aioi_rate_gradient_profile'}
    binaries|={p for b in BINARIES.values() for p in (b.parent/'lib').glob('*') if p.is_file()}
    protocol=dict(design=design,host=host(),engines=engines,source_sha256={str(p.relative_to(ROOT)):sha(p) for p in files},
        binary_sha256={str(p):sha(p) for p in binaries},original_sha256={str(p.relative_to(ROOT)):sha(p) for p in originals},
        baseline='055c7a7 frozen tree-transfer binary/libraries; never rebuild baseline',
        default='Legacy optimizer, unchanged tested moves, thresholds, bounds, roots, SPR5/K24 and warmup. Large inside-cache LRU replaces whole clear at the same4096entry/64MiB accounting ceilings; sequence tip lookup/copy work removed. Floating cache operand provenance can change; score tolerance1e-7, no bit guarantee beyond measured pairs.',
        analytic='Explicit experimental --rate-optimizer analytic. Same ML objective, coupled initial rate/eta starts and coordinate Brent including boundaries. Analytic projected BFGS replaces simplex. Defaults stay legacy; no outcome-driven deployment or model selection. Logical score/gradient trials count once; signed derivative solves counted separately: equal trials are not equal physical work.',
        convergence='exit0, feasible independent dense verifier, no-improving-tested-move within60s; configured local search only, not certified global ML. Never use killed/late outputs as converged or fabricate accuracy.',
        family='20 fresh independent families/112 inputs after source/binary freeze. Metadata-only admission. Original development diagnostic uses the formerly heldout2026122301 cohort; never tune on this fresh cohort.',
        large='3 new JC100site alignments on one balanced1000/1000 topology, modulo7 mapping and quality. No generating eta/DTL truth. Equal60000-trial panel and full all-parameter ML60s/5million cap panels. Analytic also runs under the full60s cap. Alignment replicates are not independent families.',
        timing='Serial processes only; no concurrent own builds/tests/audits. All5 fresh methods measured3 cyclic repetitions with dedicated cache and no timing reuse. Common ceilings differ from consumed time/evaluations.')
    dump(base/'protocol.json',protocol)
    with tarfile.open(base/'source-snapshot.tar.gz','w:gz') as archive:
        for p in files:archive.add(p,arcname=str(p.relative_to(ROOT)))
    generate(base,design);generate_dl(base,design)
    suite=read(base/'five-suite.json');suite['timing_epoch']='ml-gradient-fresh-2026122401';dump(base/'five-suite.json',suite)
    cases=[]
    for rep in range(3):
        seed=design['seed']+10000+rep;folder=base/'data'/f'gradient-s1000-g1000-{rep}'
        subprocess.run([str(ROOT/'build-ml-gradient/aioi_timing_benchmark'),'generate','1000','1000','100','balanced','JC','1','off',str(seed),str(folder)],check=True,capture_output=True,env=ENV)
        modulo7(folder);cases.append(dict(id=f'large-{rep}',directory=str(folder),seed=seed))
    dump(base/'large-cases.json',cases)
    dump(base/'input-sha256.json',{str(p.relative_to(base)):sha(p) for p in (base/'data').rglob('*') if p.is_file()})

def frozen(base):
    p=read(base/'protocol.json')
    for kind in ['source_sha256','original_sha256']:
        for n,h in p[kind].items():assert sha(ROOT/n)==h,n
    for n,h in p['binary_sha256'].items():assert sha(Path(n))==h,n
    for n,h in read(base/'input-sha256.json').items():assert sha(base/n)==h,n
    return p['design']

def command(d,m,cap,folder,large=False):
    source=Path(d['directory'])
    c=[str(BINARIES[m]),'infer','--species-tree',str(source/'species.nwk'),'--gene-tree',str(source/'gene.nwk') if large else d['initial'],
       '--alignment',str(source/'alignment.fasta') if large else d['alignment'],'--mapping',str(source/'mapping.tsv'),'--datatype','dna','--model','JC',
       '--parameter-mode','ml','--reconciliation','DTLX','--x-rate','auto','--root-search','all','--root-support','off',
       '--topology-moves','spr','--spr-radius','5','--candidate-refinements','24','--max-evaluations',str(cap-29),
       '--max-rounds','100','--threads','1','--seed','0','--prefix',str(folder/'aioi')]
    if large:c+=['--species-quality',str(source/'quality.tsv')]
    if m=='analytic':c+=['--rate-optimizer','analytic']
    return c

def record(d,m,cap,folder,large=False):
    if (folder/'output-sha256.json').exists():
        inv=read(folder/'output-sha256.json');assert set(inv)=={str(p.relative_to(folder)) for p in folder.rglob('*') if p.is_file() and p.name!='output-sha256.json'}
        for n,h in inv.items():assert sha(folder/n)==h
        return read(folder/'result.json')
    r=execute(command(d,m,cap,folder,large),folder,time.perf_counter()+60)
    r.update(dataset=d['id'],family=d.get('family'),suite=d.get('suite'),method=m,total_cap=cap,returned_verified=False,converged=False)
    if r['status'] in ['success','partial'] and r['finished_before_deadline']:
        v=read(folder/'aioi.run.json');assert v['scores']['feasible'];r['returned_verified']=True
        r.update(total_counted=v['search']['evaluations']+1+(v['parameter_diagnostics'] or {}).get('diagnostic_evaluations',0),
            converged=r['exit_code']==0 and v['search']['stop_reason']=='no-improving-tested-move')
        if not large:r.update(state(folder,d,cap))
    dump(folder/'result.json',r);dump(folder/'output-sha256.json',{str(p.relative_to(folder)):sha(p) for p in folder.rglob('*') if p.is_file() and p.name!='output-sha256.json'})
    print(json.dumps({k:r[k] for k in ['dataset','method','status','converged','wall_seconds']}),flush=True);return r

def run(base):
    cfg=frozen(base);rows=[]
    for i,d in enumerate(read(base/'five-datasets.json')):
        for m in (['baseline','fast','analytic'] if i%2==0 else ['analytic','fast','baseline']):
            rows.append(record(d,m,cfg['total_cap'],base/'paired'/d['id']/m));dump(base/'paired-results.json',rows)
    rows=[]
    for panel,cap,methods in [('equal-work',60000,['baseline','fast']),('full-ML',5000000,['baseline','fast','analytic'])]:
        for i,d in enumerate(read(base/'large-cases.json')):
            for m in methods if i%2==0 else methods[::-1]:
                r=record(d,m,cap,base/'large'/panel/d['id']/m,True);r['panel']=panel;rows.append(r);dump(base/'large-results.json',rows)
    frozen(base)

def summary(rows):
    result={}
    for m in sorted({r['method'] for r in rows}):
        rr=[r for r in rows if r['method']==m];fields=collections.defaultdict(lambda:collections.defaultdict(list))
        for r in rr:
            for k,v in [('seconds',r['wall_seconds']),('rss_MiB',r['process_peak_rss_bytes']/2**20 if r['process_peak_rss_bytes'] is not None else None),
                        ('RF',r.get('metrics',{}).get('unrooted_rf_normalized')),('eta_MAE',r.get('eta_absolute_error'))]:
                if v is not None:fields[k][r.get('family') or r['dataset']].append(v)
        result[m]=dict(total=len(rr),statuses=dict(collections.Counter(r['status'] for r in rr)),returned=sum(r['returned_verified'] for r in rr),
            converged=sum(r['converged'] for r in rr),family_weighted={k:dict(mean=statistics.mean(statistics.mean(v) for v in f.values()),families=len(f)) for k,f in fields.items()})
    return result

def analyze(base):
    frozen(base);rows=read(base/'paired-results.json');large=read(base/'large-results.json');pairs=[]
    for data in [rows,large]:
        groups=collections.defaultdict(dict)
        for r in data:groups[(r.get('panel','family'),r['dataset'])][r['method']]=r
        for (panel,dataset),group in groups.items():
            a,b=group['baseline'],group['fast'];q=dict(panel=panel,dataset=dataset,both_returned=a['returned_verified'] and b['returned_verified'])
            if q['both_returned']:
                va,vb=[read(Path(r['folder'])/'aioi.run.json') for r in [a,b]]
                q.update(actual_count_equal=a['total_counted']==b['total_counted'],
                    maximum_score_difference=max(abs(va['scores'][k]-vb['scores'][k]) for k in va['scores'] if isinstance(va['scores'][k],(float,int)) and not isinstance(va['scores'][k],bool)),
                    model_equal=va['model']==vb['model'],search_equal=va['search']==vb['search'],
                    tree_bytes_equal=(Path(a['folder'])/'aioi.gene_tree.nwk').read_bytes()==(Path(b['folder'])/'aioi.gene_tree.nwk').read_bytes(),
                    trace_bytes_equal=(Path(a['folder'])/'aioi.search.jsonl').read_bytes()==(Path(b['folder'])/'aioi.search.jsonl').read_bytes())
            pairs.append(q)
    dump(base/'analysis.json',dict(paired=summary(rows),large={p:summary([r for r in large if r['panel']==p]) for p in ['equal-work','full-ML']},agreement=pairs))
    dump(base/'inventory.json',{str(p.relative_to(base)):sha(p) for p in base.rglob('*') if p.is_file() and p.name!='inventory.json'})

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['setup','run','analyze']);p.add_argument('directory',type=Path);a=p.parse_args();globals()[a.stage](a.directory.resolve())
