"""Frozen full-ML scaling and fresh family study; development-only Python.

Paired native versions have identical search settings/ceilings. Actual evaluation
counts, states and emitted trees are checked separately. A timeout is never a
converged estimate or assigned an accuracy. The all-five runner uses this suite.
"""
import argparse, collections, json, math, random, statistics, subprocess, tarfile, time
from pathlib import Path
from fair_compare import execute, read, dump, sha, host, engine, ENV
from recipient_nni_study import generate, state, ROOT
from recipient_nni_fresh import generate_dl
from recipient_nni_returns import modulo7
from final_aggregation_agreement import agreement, numeric_agreement

EXE={'baseline':Path('/opt/benchmark/user/repos/aioi/build-recipient-nni/aioi'),
     'fast':ROOT/'build-tree-transfer/aioi'}
GENERATOR=ROOT/'build-tree-transfer/aioi_timing_benchmark'

def setup(base):
    assert not base.exists();base.mkdir(parents=True)
    design=dict(seed=2026122301,pure_families=4,DTLX_families=8,MSC_controls=4,
                eta=[0,.15,.3,.6],sites=[100,500],total_cap=500000,
                wall_seconds=60.,large_cap=5000000,large_equal_cap=60000,
                large_replicates=3,bootstrap_seed=2026122302,bootstrap_repeats=5000)
    old=read(Path('/opt/benchmark/user/repos/aioi/benchmarks/results/recipient-nni-heldout/protocol.json'))
    assert sha(EXE['baseline'])==old['binary_sha256']['build-recipient-nni/aioi']
    for name,h in old['binary_sha256'].items():
        if name.startswith('build-recipient-nni/'):assert sha(Path('/opt/benchmark/user/repos/aioi')/name)==h
    files=[ROOT/'CMakeLists.txt',ROOT/'AGENTS.md',ROOT/'AIOI_SPEC.md',ROOT/'CODEX_PROMPT.md']
    for directory in ['src','include','cmake','tests','benchmarks']:
        files += [p for p in (ROOT/directory).rglob('*') if p.is_file() and p.suffix in
                  ['.cpp','.hpp','.cmake','.py','.json'] and 'results' not in p.parts]
    originals=[p for p in (ROOT/'aioi_codex_spec_v0.3.0').rglob('*') if p.is_file()]+[ROOT/'aioi_codex_spec_v0.3.0.zip']
    engines={m:engine(p) for m,p in EXE.items()}
    binaries=[*EXE.values(),GENERATOR,*[p for b in EXE.values() for p in (b.parent/'lib').glob('*') if p.is_file()]]
    protocol=dict(design=design,host=host(),engines=engines,
                  source_sha256={str(p.relative_to(ROOT)):sha(p) for p in files},
                  binary_sha256={str(p):sha(p) for p in binaries},
                  original_sha256={str(p.relative_to(ROOT)):sha(p) for p in originals},
                  baseline_source='3939dc0; verified frozen recipient-nni binary/libraries; old source snapshot retained in recipient-nni-heldout',
                  precision='Same model, X1 weights, search order/radius/shortlist/ML schedule/tolerances, seed and worker. Structured linear solve checked against independent explicit dense matrix; same biological equation retry, no dummy score or model fallback. Lazy large-tree cache traversal can change physical work, not tested moves.',
                  agreement='Actual counted trials, fitted states, tree and search trace compared; final score tolerance1e-7; resource/counter fields excluded. Small models preserve historical arithmetic. Equal ceilings are not equal consumed time.',
                  convergence='Within60s, exit0, stop_reason=no-improving-tested-move, final independent dense verification and feasible score. Partial/max-evaluations/max-rounds/timeout are separate rows. Local configured-search convergence, not certified global ML optimum.',
                  large_scope='1000 species/1000 genes, balanced tree,100 JC sites, modulo7 mapping, quality .75+.03*(i%8),3 new alignment seeds on one fixed topology/mapping. No generating eta/DTL truth; no fabricated parameter error. Auto eta/ML rates/branches/root-all/SPR5/K24/100rounds/5million trial safety ceiling. Fresh family parameter/topology accuracy assessed separately.',
                  family_scope='Fresh seed2026122301 after source/binary freeze; metadata-only DL/DTLX admission6..24 copies/>=4 observed species; pure-X1 and MSC controls;20 families/112 inputs. All five methods on every input,3 serial cyclic repetitions,60s ceilings, dedicated fresh cache; no historical timing reuse.',
                  timing='Serial timed processes; no own concurrent builds/tests/audits. Host is shared: recorded conditions do not guarantee exclusive CPU load or thermal state.',
                  uncertainty='Prefix/eta conditions share a family. Family-weighted means;5000 family bootstrap.3 large seeds are alignment replicates, not3 independent evolutionary families.')
    dump(base/'protocol.json',protocol)
    with tarfile.open(base/'source-snapshot.tar.gz','w:gz') as archive:
        for p in files:archive.add(p,arcname=str(p.relative_to(ROOT)))
    generate(base,design);generate_dl(base,design)
    suite=read(base/'five-suite.json');suite['timing_epoch']='full-ml-heldout-2026122301'
    dump(base/'five-suite.json',suite)
    cases=[]
    for rep in range(design['large_replicates']):
        seed=design['seed']+10000+rep;folder=base/'data'/f'full-s1000-g1000-{rep}'
        subprocess.run([str(GENERATOR),'generate','1000','1000','100','balanced','JC','1','off',str(seed),str(folder)],check=True,capture_output=True,env=ENV)
        modulo7(folder)
        cases.append(dict(id=f'large-{rep}',replicate=rep,seed=seed,directory=str(folder)))
    dump(base/'large-cases.json',cases)
    dump(base/'input-sha256.json',{str(p.relative_to(base)):sha(p) for p in (base/'data').rglob('*') if p.is_file()})
    print(json.dumps(dict(stage='setup',families=20,inputs=112,large_alignment_replicates=3)),flush=True)

def frozen(base):
    p=read(base/'protocol.json')
    for key in ['source_sha256','original_sha256']:
        for name,h in p[key].items():assert sha(ROOT/name)==h,name
    for name,h in p['binary_sha256'].items():assert sha(Path(name))==h,name
    for name,h in read(base/'input-sha256.json').items():assert sha(base/name)==h,name
    return p['design']

def command(d,m,cap,folder,large=False):
    source=Path(d['directory'])
    args=[str(EXE[m]),'infer','--species-tree',str(source/'species.nwk'),
          '--gene-tree',str(source/'gene.nwk') if large else d['initial'],
          '--alignment',str(source/'alignment.fasta') if large else d['alignment'],
          '--mapping',str(source/'mapping.tsv'),'--datatype','dna','--model','JC',
          '--parameter-mode','ml','--reconciliation','DTLX','--x-rate','auto',
          '--root-search','all','--root-support','off','--topology-moves','spr','--spr-radius','5',
          '--candidate-refinements','24','--max-evaluations',str(cap-29),'--max-rounds','100',
          '--threads','1','--seed','0','--prefix',str(folder/'aioi')]
    if large:args+=['--species-quality',str(source/'quality.tsv')]
    return args

def recorded(d,m,cap,folder,large=False):
    if (folder/'result.json').exists():
        inventory=read(folder/'output-sha256.json')
        actual={str(p.relative_to(folder)) for p in folder.rglob('*') if p.is_file() and p.name!='output-sha256.json'}
        assert actual==set(inventory),folder
        for name,h in inventory.items():assert sha(folder/name)==h,folder/name
        return read(folder/'result.json')
    r=execute(command(d,m,cap,folder,large),folder,time.perf_counter()+60)
    r.update(dataset=d['id'],family=d.get('family'),suite=d.get('suite'),method=m,total_cap=cap,
             budget_seconds=60.,replicate=d.get('replicate'),returned_verified=False,converged=False)
    if r['exit_code'] in [0,6] and r['finished_before_deadline']:
        v=read(folder/'aioi.run.json');search=v['search'];assert search['final_verification_evaluations']==1
        count=search['evaluations']+1+(v['parameter_diagnostics'] or {}).get('diagnostic_evaluations',0)
        assert count<=cap and v['runtime']['threads']==1 and v['model']['criterion']=='ml'
        r.update(returned_verified=v['scores']['feasible'],total_counted=count,search=search,
                 scores=v['scores'],eta=v['model']['eta'],rates=v['model']['dtl_parameters'])
        r['converged']=bool(r['returned_verified'] and r['exit_code']==0 and search['stop_reason']=='no-improving-tested-move')
        if not large:r.update(state(folder,d,cap))
    dump(folder/'result.json',r)
    dump(folder/'output-sha256.json',{str(p.relative_to(folder)):sha(p) for p in folder.rglob('*') if p.is_file() and p.name!='output-sha256.json'})
    return r

def run(base):
    cfg=frozen(base);rows=[]
    for i,d in enumerate(read(base/'five-datasets.json')):
        for m in (['baseline','fast'] if i%2==0 else ['fast','baseline']):
            r=recorded(d,m,cfg['total_cap'],base/'paired'/d['id']/m);rows.append(r)
            dump(base/'paired-results.json',rows)
            print(json.dumps(dict(stage='paired',dataset=d['id'],method=m,status=r['status'],converged=r['converged'],seconds=r['wall_seconds'])),flush=True)
    rows=[]
    for panel,cap in [('equal-work',cfg['large_equal_cap']),('full-ML',cfg['large_cap'])]:
        for i,d in enumerate(read(base/'large-cases.json')):
            for m in (['baseline','fast'] if i%2==0 else ['fast','baseline']):
                r=recorded(d,m,cap,base/'large'/panel/d['id']/m,True);r['panel']=panel;rows.append(r)
                dump(base/'large-results.json',rows)
                print(json.dumps(dict(stage='large',panel=panel,dataset=d['id'],method=m,status=r['status'],converged=r['converged'],seconds=r['wall_seconds'],rss=r['process_peak_rss_bytes'])),flush=True)
    frozen(base)

def analyze(base):
    cfg=frozen(base);rows=read(base/'paired-results.json');large=read(base/'large-results.json')
    pairs=collections.defaultdict(dict)
    for r in rows:pairs[r['dataset']][r['method']]=r
    checks=[];deltas=[];ratios=collections.defaultdict(list)
    for key,pair in pairs.items():
        a,b=[pair[m] for m in ['baseline','fast']]
        check=dict(dataset=key,both_returned=a['returned_verified'] and b['returned_verified'])
        if check['both_returned']:
            va,vb=[read(Path(r['folder'])/'aioi.run.json') for r in [a,b]]
            check.update(score_difference=agreement(va,vb),actual_count_equal=a['total_counted']==b['total_counted'])
            for suffix in ['gene_tree.nwk','search.jsonl']:
                assert (Path(a['folder'])/('aioi.'+suffix)).read_bytes()==(Path(b['folder'])/('aioi.'+suffix)).read_bytes(),(key,suffix)
            assert check['actual_count_equal'] and a['metrics']==b['metrics']
            assert a['converged']==b['converged'];ratios[a['family']].append(math.log(b['wall_seconds']/a['wall_seconds']))
        checks.append(check)
    summaries={}
    for m in EXE:
        selected=[r for r in rows if r['method']==m];families=collections.defaultdict(lambda:collections.defaultdict(list))
        for r in selected:
            for field,value in [('seconds',r['wall_seconds']),('rss_MiB',r['process_peak_rss_bytes']/2**20 if r['process_peak_rss_bytes'] is not None else None),
                                ('RF',r.get('metrics',{}).get('unrooted_rf_normalized')),('eta_MAE',r.get('eta_absolute_error'))]:
                if value is not None:families[field][r['family']].append(value)
        summaries[m]=dict(statuses=dict(collections.Counter(r['status'] for r in selected)),total=len(selected),
                          returned=sum(r['returned_verified'] for r in selected),converged=sum(r['converged'] for r in selected),
                          family_weighted={k:dict(mean=statistics.mean(statistics.mean(v) for v in values.values()),families=len(values)) for k,values in families.items()})
    if ratios:
        values=[statistics.mean(v) for v in ratios.values()];rng=random.Random(cfg['bootstrap_seed'])
        boot=sorted(math.exp(statistics.mean(rng.choices(values,k=len(values)))) for _ in range(cfg['bootstrap_repeats']))
        ratio=dict(geometric_mean=math.exp(statistics.mean(values)),ci95=[boot[124],boot[4874]],families=len(values))
    else:ratio=None
    large_checks=[]
    grouped=collections.defaultdict(dict)
    for r in large:grouped[(r['panel'],r['dataset'])][r['method']]=r
    for key,p in grouped.items():
        q=dict(panel=key[0],dataset=key[1],both_returned=all(r['returned_verified'] for r in p.values()))
        if q['both_returned']:
            a,b=[read(Path(p[m]['folder'])/'aioi.run.json') for m in EXE]
            q.update(score_difference=agreement(a,b),actual_count_equal=p['baseline']['total_counted']==p['fast']['total_counted'])
            assert q['actual_count_equal']
            assert (Path(p['baseline']['folder'])/'aioi.gene_tree.nwk').read_bytes()==(Path(p['fast']['folder'])/'aioi.gene_tree.nwk').read_bytes()
            numeric_agreement([json.loads(x) for x in (Path(p['baseline']['folder'])/'aioi.search.jsonl').read_text().splitlines()],
                              [json.loads(x) for x in (Path(p['fast']['folder'])/'aioi.search.jsonl').read_text().splitlines()])
        large_checks.append(q)
    result=dict(paired=summaries,agreement=checks,large_agreement=large_checks,family_time_ratio=ratio,
                maximum_final_score_difference=max([q.get('score_difference',0) for q in checks+large_checks]),
                large={panel:{m:dict(total=len(rr),statuses=dict(collections.Counter(r['status'] for r in rr)),returned=sum(r['returned_verified'] for r in rr),
                       converged=sum(r['converged'] for r in rr),seconds=[r['wall_seconds'] for r in rr],rss_MiB=[r['process_peak_rss_bytes']/2**20 if r['process_peak_rss_bytes'] is not None else None for r in rr])
                       for m in EXE for rr in [[r for r in large if r['panel']==panel and r['method']==m]]} for panel in ['equal-work','full-ML']})
    dump(base/'analysis.json',result);print(json.dumps({k:v for k,v in result.items() if k not in ['agreement','large_agreement']}),flush=True)
    inventory={str(p.relative_to(base)):sha(p) for p in base.rglob('*') if p.is_file() and p.name!='inventory.json'}
    dump(base/'inventory.json',inventory)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('stage',choices=['setup','run','analyze']);parser.add_argument('directory',type=Path)
    args=parser.parse_args();globals()[args.stage](args.directory.resolve())
