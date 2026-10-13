"""Frozen exact-work and equal-wall-time root/inside reuse study (development only).

The wall-time experiment deliberately uses an identical, prespecified portfolio
of completed CLI checkpoints. It needs no time-limit patch to either engine.
An interrupted process contributes cost but no fabricated incumbent; only a
fully emitted, verified result can be selected. This is not native CLI resume.
"""
import argparse, collections, copy, hashlib, importlib.metadata, json, math, os
import platform, random, re, signal, statistics, subprocess, tarfile, time
from pathlib import Path
import numpy as np
import msprime
from dtlx_generate import undated_history, rename, newick, nested, forward_x1, jc_sequences
from msc_search_study import species_tree
from trees import parse, summary, nj_start
from conditions_metrics import metrics

ROOT=Path(__file__).resolve().parents[2]
EXE={'baseline':ROOT/'build-rate-reuse/aioi','reuse':ROOT/'build-inside-reuse/aioi'}
KERNEL={'baseline':ROOT/'build-inside-baseline-headers/aioi_timing_benchmark',
        'reuse':ROOT/'build-inside-reuse/aioi_timing_benchmark'}
ENV=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1')
def read(p):return json.loads(p.read_text())
def dump(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def frozen(base):
    p=read(base/'protocol.json')
    for group in ['source_sha256','binary_sha256','original_sha256']:
        for name,h in p[group].items():assert sha(ROOT/name)==h,name
    if (base/'input-sha256.json').exists():
        for name,h in read(base/'input-sha256.json').items():assert sha(base/name)==h,name
    return p

def setup(base):
    assert not base.exists(),'preserve earlier studies';base.mkdir(parents=True)
    files=sorted({ROOT/'AGENTS.md',ROOT/'AIOI_SPEC.md',ROOT/'CODEX_PROMPT.md',ROOT/'CMakeLists.txt',ROOT/'dependencies.lock.json',
        ROOT/'benchmarks/timing_scaling.cpp',*[p for folder in ['src','include','cmake','tests','reference','schemas','benchmarks/generax'] for p in (ROOT/folder).rglob('*') if p.is_file() and p.suffix in ['.cpp','.hpp','.cmake','.py','.json']]})
    binaries=sorted({*EXE.values(),*KERNEL.values(),ROOT/'build-rate-reuse/libaioi_core.a',ROOT/'build-inside-reuse/libaioi_core.a',
        *[p for b in EXE.values() for p in (b.parent/'lib').glob('*') if p.is_file()]})
    originals=sorted([*[p for p in (ROOT/'aioi_codex_spec_v0.3.0').rglob('*') if p.is_file()],ROOT/'aioi_codex_spec_v0.3.0.zip'])
    design=dict(seed=2026121501,pure_families=4,DTLX_families=8,MSC_controls=4,eta=[0,.15,.3,.6],sites=[100,500],starts=['NJ'],
        equal_total_evaluations=60000,post_search_reserve=29,process_watchdog_seconds=60,rounds=100,threads=1,
        wall_budgets_seconds=[2.0],wall_replicates=2,portfolio_total_caps=[256,1024,4096,16384,65536,262144],cleanup_reserve_seconds=.02,
        family_bootstrap_replicates=5000,bootstrap_seed=2026121502)
    protocol=dict(design=design,baseline_source='47a3695 (frozen build-rate-reuse)',host=platform.platform(),processor=subprocess.check_output(['/usr/sbin/sysctl','-n','machdep.cpu.brand_string'],text=True).strip(),
        selection='Fresh seed after correctness; copy6..24/observed_species>=4 admission for DTLX only; no outcome/discordance selection. No MSC guidance, eta penalty or accuracy-driven tuning.',
        equal_work='Same 60000 counted allowance incl <=28 parameter diagnostics+1 dense verification. Returned scientific states and search trace must match exactly; all cache-hit trials charged.',
        equal_time='Identical ascending evaluation-cap portfolio from the same NJ input. End-to-end steady-clock window includes launches, startup, calibration, all searches, dense verification, diagnostics and normal outputs; earlier completed incumbents retained. Choose strictly highest actual objective, first wins ties. Stop on convergence or deadline; unfinished/late output is ineligible. Cleanup reserve .02s; report observed elapsed/overrun. Metadata/accuracy analysis after window excluded for both. No uncharged pilot, native time-limit or resume claim.',
        eta_truth='Known generating X1 eta for pure-X1/DTLX only; MSC eta is descriptive, never assigned a zero truth.',
        uncertainty='Average inputs then wall replicates within underlying independent family; paired family bootstrap, never treat eta prefixes/sites/repeats as independent.',
        kernel='Four inside eta evaluations (0,.3,1,.3), actual root/eta profiles on8 roots through32genes or4 roots above (32 profile trials through128genes,8 above), and coupled rate fits through100genes. Includes full root candidate generation, initialization and final diagnostics. Same trials/checksum/root states; 1warmup+3repeats through100genes,1repeat above100;30s cap. Process RSS from time-l includes normal and signaled child exits.',
        scalability='1000gene tips with8/50/1000species, balanced/ladder exported native inputs; fixed rates/eta and ML/auto-eta,32 search trials/one round/60s watchdog. Root-search all, NNI, one candidate refinement, root-support off. Budgeted output is partial inference, not convergence/maximum-size acceptance; parser failures/timeouts retained. All work/final verification/diagnostics/output and interrupted RSS included.',
        memory='End-to-end exact process peak RSS from macOS time-l/wait4, including killed children by signaling only its owned child. Whole portfolio peak is max over all attempts, including interrupted work; runtime-record RSS also retained. No sampling thread or extra analysis core. Cache counters are operational diagnostics, excluded only from scientific state equality.',
        versions={n:importlib.metadata.version(n) for n in ['numpy','msprime']},source_sha256={str(p.relative_to(ROOT)):sha(p) for p in files},
        binary_sha256={str(p.relative_to(ROOT)):sha(p) for p in binaries},original_sha256={str(p.relative_to(ROOT)):sha(p) for p in originals})
    old=read(ROOT/'benchmarks/results/rate-reuse-heldout/protocol.json')
    for p in [EXE['baseline'],*[p for p in (EXE['baseline'].parent/'lib').glob('*') if p.is_file()]]:
        assert sha(p)==old['binary_sha256'][str(p.relative_to(ROOT))],'baseline changed'
    dump(base/'protocol.json',protocol)
    with tarfile.open(base/'source-snapshot.tar.gz','w:gz') as t:
        for p in files:t.add(p,arcname=str(p.relative_to(ROOT)))
    rows=[];families=[];attempts=[];seed=design['seed']
    def emit(fid,s,h,mapping,meta,etas):
        folder=base/'data'/fid;folder.mkdir(parents=True)
        (folder/'species.nwk').write_text(s+'\n');(folder/'H.nwk').write_text(newick(h)+'\n')
        (folder/'mapping.tsv').write_text('gene\tspecies\n'+''.join(f'{g}\t{sp}\n' for g,sp in sorted(mapping.items())))
        dump(folder/'history.json',meta);families.append(dict(family=fid,**meta))
        for ei,eta in enumerate(etas):
            drawseed=seed+len(families)*100000+ei*1000;blocks=[]
            g=forward_x1(h,eta,np.random.default_rng(drawseed),blocks) if eta is not None else copy.deepcopy(h)
            used=[n for b in blocks for n in [b['u'],b['v']]];assert len(used)==len(set(used))
            truth=folder/f'eta-{eta}.G.nwk';truth.write_text(newick(g)+'\n');dump(folder/f'eta-{eta}.x1.json',dict(eta=eta,blocks=blocks))
            seq=jc_sequences(g,500,np.random.default_rng(drawseed+123))
            for sites in design['sites']:
                short={g:v[:sites] for g,v in seq.items()};fa=folder/f'eta-{eta}.n{sites}.fasta'
                fa.write_text(''.join(f'>{g}\n{v}\n' for g,v in sorted(short.items())))
                gt=folder/f'eta-{eta}.n{sites}.NJ.nwk';gt.write_text(nj_start(short,drawseed+sites))
                rows.append(dict(id=f'{fid}-eta{eta}-n{sites}',family=fid,suite=meta['suite'],sites=sites,start='NJ',eta_true=eta,
                    directory=str(folder),alignment=str(fa),initial=str(gt),truth=str(truth),genes=len(mapping),species=len(summary(parse(s))[0])))
    for f in range(design['pure_families']):
        n=8 if f%2==0 else 16;s=species_tree([f'S{i:02d}' for i in range(n)],.1,'balanced' if f%2==0 else 'ladder');h=nested(s)
        rng=np.random.default_rng(seed+f+90000)
        def lengths(node):
            node['length']=float(rng.uniform(.025,.15))*(.25 if node['children'] and f<2 else 1)
            for c in node['children']:lengths(c)
        lengths(h);mapping,old=rename(h);emit(f'pure-{f:02d}',s,h,mapping,dict(suite='pure-X1',generating_rates=[0,0,0],old_labels=old),design['eta'])
    for f in range(design['DTLX_families']):
        n=8 if f%2==0 else 16;s=species_tree([f'S{i:02d}' for i in range(n)],.1,'balanced' if f%2==0 else 'ladder')
        rates=[(.03,.01,.1),(.12,.06,.2),(.05,.2,.15),(.2,.1,.3)][f%4];rng=np.random.default_rng(seed+f+50000)
        for attempt in range(10000):
            try:h,events,origin=undated_history(s,rng,rates)
            except RuntimeError:attempts.append(dict(family=f,attempt=attempt,accepted=False,reason='event_cap'));continue
            if h and h['children']:
                mapping,old=rename(h)
                if 6<=len(mapping)<=24 and len(set(mapping.values()))>=4:attempts.append(dict(family=f,attempt=attempt,accepted=True));break
            attempts.append(dict(family=f,attempt=attempt,accepted=False,reason='copy_or_species_count'))
        else:raise RuntimeError('DTLX generation exhausted')
        emit(f'dtlx-{f:02d}',s,h,mapping,dict(suite='DTLX',generating_rates=rates,events=events,origin=origin,old_labels=old),design['eta'])
    for f in range(design['MSC_controls']):
        n=8 if f%2==0 else 16;pop=.05 if f<2 else .5;shape='balanced' if f%2==0 else 'ladder';drawseed=seed+2000000+f
        s=species_tree([f'S{i:02d}' for i in range(n)],.1,shape)
        demography=msprime.Demography.from_species_tree(s,initial_size=pop,generation_time=1,time_units='yr')
        seq=msprime.sim_ancestry(samples={v['label']:1 for v in parse(s)[0] if not v['children']},demography=demography,ploidy=1,recombination_rate=0,sequence_length=1,random_seed=drawseed)
        labels={u:seq.population(seq.node(u).population).metadata['name'] for u in seq.samples()};h=nested(seq.first().as_newick(node_labels=labels))
        def scale(node):
            node['length']*=.1
            for c in node['children']:scale(c)
        scale(h);mapping,old=rename(h);fid=f'msc-{f:02d}'
        emit(fid,s,h,mapping,dict(suite='MSC',population=pop,shape=shape,seed=drawseed,old_labels=old),[None]);seq.dump(str(base/'data'/fid/'ancestry.trees'))
    assert len(rows)==104 and len(families)==16
    dump(base/'datasets.json',rows);dump(base/'generation.json',dict(families=families,attempts=attempts))
    kernels=[]
    for ns,ng in [(8,16),(32,32),(50,100),(128,128),(8,1000),(50,1000),(512,512),(1000,1000)]:
        for shape in ['balanced','ladder']:
            for mode in ['evaluate','root-profile']+(['rate-fit'] if ng<=100 else []):
                kernels.append(dict(id=f'{mode}-s{ns}-g{ng}-{shape}-JC',ns=ns,ng=ng,shape=shape,mode=mode,model='JC',sites=100,repeats=3 if ng<=100 else 1))
    dump(base/'kernels.json',kernels)
    scales=[]
    for ns in [8,50,1000]:
        for shape in ['balanced','ladder']:
            folder=base/'data'/f'scale-s{ns}-g1000-{shape}'
            args=[str(KERNEL['reuse']),'generate',str(ns),'1000','100',shape,'JC','1','off',str(seed),str(folder)]
            subprocess.run(args,capture_output=True,text=True,check=True,env=ENV)
            dump(folder/'rates.json',dict(duplication=.02,transfer=.01,loss=.3))
            for mode in ['fixed','ml']:
                scales.append(dict(id=f'scale-s{ns}-g1000-{shape}-{mode}',species=ns,genes=1000,shape=shape,parameter_mode=mode,directory=str(folder),search_cap=32,watchdog=60))
    dump(base/'scales.json',scales)
    dump(base/'input-sha256.json',{str(p.relative_to(base)):sha(p) for p in (base/'data').rglob('*') if p.is_file()})
    frozen(base);print(json.dumps(dict(inputs=len(rows),families=len(families),kernels=len(kernels))),flush=True)

def command(d,method,cap,folder,profile=False):
    args=[str(EXE[method]),'infer','--species-tree',str(Path(d['directory'])/'species.nwk'),'--gene-tree',d['initial'],'--alignment',d['alignment'],'--mapping',str(Path(d['directory'])/'mapping.tsv'),
        '--datatype','dna','--model','JC','--parameter-mode','ml','--reconciliation','DTLX','--x-rate','auto','--root-search','all','--root-support','off','--topology-moves','spr','--spr-radius','5','--candidate-refinements','24',
        '--max-evaluations',str(cap-29),'--max-rounds','100','--threads','1','--seed','0','--prefix',str(folder/'aioi')]
    if profile:args+=['--profile-timing',str(folder/'timing.json')]
    return args

def execute(args,folder,deadline):
    # macOS libproc.h: list only children of our time wrapper. Keep that
    # wrapper alive to reap its child and report exact wait4 peak RSS on timeout.
    import ctypes
    lib=ctypes.CDLL('/usr/lib/libproc.dylib')
    lib.proc_listchildpids.argtypes=[ctypes.c_int,ctypes.c_void_p,ctypes.c_int]
    lib.proc_listchildpids.restype=ctypes.c_int
    assert not folder.exists(),'inspect interrupted run directory';folder.mkdir(parents=True);dump(folder/'command.json',args)
    started=time.perf_counter();expired=False;resource_fallback=False
    process=subprocess.Popen(['/usr/bin/time','-l',*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=ENV,start_new_session=True)
    try:out,err=process.communicate(timeout=max(0,deadline-time.perf_counter()))
    except subprocess.TimeoutExpired:
        expired=True;pids=(ctypes.c_int*64)();lib.proc_listchildpids(process.pid,pids,ctypes.sizeof(pids));killed=0
        for pid in pids:
            if pid<=0:continue
            try:
                if os.getpgid(pid)==process.pid:os.kill(pid,signal.SIGKILL);killed+=1
            except ProcessLookupError:pass
        try:out,err=process.communicate(timeout=1)
        except subprocess.TimeoutExpired:
            resource_fallback=True
            try:os.killpg(process.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            out,err=process.communicate()
    finished=time.perf_counter();(folder/'stdout.log').write_text(out);(folder/'stderr.log').write_text(err)
    r=dict(folder=str(folder),exit_code=process.returncode,status='timeout' if expired else 'success' if process.returncode==0 else 'partial' if process.returncode==6 else 'failed',wall_seconds=finished-started,finished_before_deadline=finished<=deadline,resource_fallback=resource_fallback)
    cpu=re.search(r'([.\d]+)\s+real\s+([.\d]+)\s+user\s+([.\d]+)\s+sys',err)
    if cpu:r['cpu_seconds']=float(cpu[2])+float(cpu[3])
    memory=re.search(r'([0-9]+)\s+maximum resident set size',err)
    r['process_peak_rss_bytes']=int(memory[1]) if memory else None
    return r

def scientific_diagnostics(record):
    if record is None:return None
    return {k:v for k,v in record.items() if k not in ['DTL_backend_builds','DTL_backend_reuses'] and not k.startswith('DTL_rate_')}

def state(row,d):
    r=read(Path(row['folder'])/'aioi.run.json')
    assert r['runtime']['threads']==1 and r['msc_eta'] is None and r['local_msc'] is None and r['model']['x_penalty']==0
    assert r['model']['criterion']=='ml' and r['search']['final_verification_evaluations']==1
    counted=r['search']['evaluations']+1+r['parameter_diagnostics']['diagnostic_evaluations']
    assert counted<=row['total_cap']
    return dict(runtime_peak_rss_bytes=r['runtime']['peak_rss_bytes'],total_counted=counted,eta=r['model']['eta'],objective=r['scores']['objective_value'],
        eta_absolute_error=abs(r['model']['eta']-d['eta_true']) if d['eta_true'] is not None else None,
        metrics=metrics(parse(Path(d['truth']).read_text()),parse((Path(row['folder'])/'aioi.gene_tree.nwk').read_text())))

def run(base):
    cfg=frozen(base)['design'];data=read(base/'datasets.json');rows=[]
    for i,d in enumerate(data):
        for method in (['baseline','reuse'] if i%2==0 else ['reuse','baseline']):
            folder=base/'equal-work'/d['id']/method
            if (folder/'result.json').exists():r=read(folder/'result.json')
            else:
                cap=cfg['equal_total_evaluations'];r=execute(command(d,method,cap,folder),folder,time.perf_counter()+cfg['process_watchdog_seconds'])
                r.update(dataset=d['id'],family=d['family'],suite=d['suite'],method=method,total_cap=cap)
                if r['exit_code'] in [0,6]:r.update(state(r,d))
                dump(folder/'result.json',r)
            rows.append(r);dump(base/'equal-work-results.json',rows);print(json.dumps(dict(stage='equal-work',dataset=d['id'],method=method,status=r['status'],seconds=r['wall_seconds'])),flush=True)
    walls=[]
    for rep in range(cfg['wall_replicates']):
        for i,d in enumerate(data):
            for budget in cfg['wall_budgets_seconds']:
                for method in (['baseline','reuse'] if (i+rep)%2==0 else ['reuse','baseline']):
                    folder=base/'equal-time'/str(budget)/str(rep)/d['id']/method
                    if (folder/'result.json').exists():r=read(folder/'result.json')
                    else:
                        assert not folder.exists(),'inspect interrupted portfolio';folder.mkdir(parents=True)
                        begun=time.perf_counter();deadline=begun+budget;stopping=deadline-cfg['cleanup_reserve_seconds'];attempts=[];best=None;best_score=-math.inf
                        for cap in cfg['portfolio_total_caps']:
                            if time.perf_counter()>=stopping:break
                            trial=folder/str(cap);a=execute(command(d,method,cap,trial),trial,stopping);a['total_cap']=cap
                            eligible=a['exit_code'] in [0,6] and a['finished_before_deadline']
                            if eligible:
                                record=read(trial/'aioi.run.json');score=record['scores']['objective_value'];eligible=score is not None and time.perf_counter()<deadline
                                if eligible and score>best_score:best=trial;best_score=score
                            a['selection_check_seconds']=time.perf_counter()-begun
                            a['eligible']=eligible;attempts.append(a)
                            if a['status']=='timeout' or a['exit_code'] not in [0,6] or a['exit_code']==0:break
                        elapsed=time.perf_counter()-begun
                        r=dict(dataset=d['id'],family=d['family'],suite=d['suite'],method=method,replicate=rep,budget_seconds=budget,wall_seconds=elapsed,
                            overrun_seconds=max(0,elapsed-budget),process_peak_rss_bytes=max((a['process_peak_rss_bytes'] for a in attempts if a['process_peak_rss_bytes'] is not None),default=None),memory_complete=all(a['process_peak_rss_bytes'] is not None for a in attempts),attempts=attempts,status='returned' if best else 'no_completed_result',selected_folder=str(best) if best else None,
                            launched_counted_allowances=sum(a['total_cap'] for a in attempts),completed_total_counted=0)
                        for a in attempts:
                            if a['exit_code'] in [0,6]:
                                v=read(Path(a['folder'])/'aioi.run.json');r['completed_total_counted']+=v['search']['evaluations']+1+v['parameter_diagnostics']['diagnostic_evaluations']
                        if best:
                            selected=next(a for a in attempts if a['folder']==str(best));r.update(state(selected,d));r['selected_total_cap']=selected['total_cap']
                        dump(folder/'result.json',r)
                    walls.append(r);dump(base/'equal-time-results.json',walls);print(json.dumps(dict(stage='equal-time',dataset=d['id'],method=method,rep=rep,status=r['status'],cap=r.get('selected_total_cap'),seconds=r['wall_seconds'])),flush=True)
    kernels=[]
    for i,k in enumerate(read(base/'kernels.json')):
        for method in (['baseline','reuse'] if i%2==0 else ['reuse','baseline']):
            folder=base/'kernels'/k['id']/method
            if (folder/'result.json').exists():r=read(folder/'result.json')
            else:
                args=[str(KERNEL[method]),k['mode'],str(k['ns']),str(k['ng']),str(k['sites']),k['shape'],k['model'],str(k['repeats']),'on',str(cfg['seed'])]
                r=execute(args,folder,time.perf_counter()+30);r.update(case=k['id'],method=method)
                dump(folder/'result.json',r)
            kernels.append(r);dump(base/'kernel-results.json',kernels);print(json.dumps(dict(stage='kernel',case=k['id'],method=method,status=r['status'],seconds=r['wall_seconds'])),flush=True)
    frozen(base)

def scale(base):
    frozen(base);rows=[]
    for i,c in enumerate(read(base/'scales.json')):
        d=Path(c['directory'])
        for method in (['baseline','reuse'] if i%2==0 else ['reuse','baseline']):
            folder=base/'scales'/c['id']/method
            if (folder/'result.json').exists():r=read(folder/'result.json')
            else:
                args=[str(EXE[method]),'infer','--species-tree',str(d/'species.nwk'),'--gene-tree',str(d/'gene.nwk'),'--mapping',str(d/'mapping.tsv'),'--alignment',str(d/'alignment.fasta'),'--species-quality',str(d/'quality.tsv'),'--datatype','dna','--model','JC','--reconciliation','DTLX','--dtl-parameters',str(d/'rates.json'),'--parameter-mode',c['parameter_mode'],'--x-rate','auto' if c['parameter_mode']=='ml' else 'fixed:0.3','--root-search','all','--root-support','off','--topology-moves','nni','--candidate-refinements','1','--max-evaluations',str(c['search_cap']),'--max-rounds','1','--threads','1','--prefix',str(folder/'aioi')]
                r=execute(args,folder,time.perf_counter()+c['watchdog']);r.update(case=c['id'],method=method)
                if r['exit_code'] in [0,6]:
                    a=read(folder/'aioi.run.json');r.update(total_counted=a['search']['evaluations']+1+(a['parameter_diagnostics']['diagnostic_evaluations'] if a['parameter_diagnostics'] else 0),eta=a['model']['eta'],scores=a['scores'],search=a['search'])
                dump(folder/'result.json',r)
            rows.append(r);dump(base/'scale-results.json',rows);print(json.dumps(dict(case=c['id'],method=method,status=r['status'],seconds=r['wall_seconds'],RSS=r['process_peak_rss_bytes'])),flush=True)
    frozen(base)

def bootstrap(values,cfg):
    rng=random.Random(cfg['bootstrap_seed']);n=len(values)
    if not n:return None
    draws=sorted(statistics.mean(values[rng.randrange(n)] for _ in range(n)) for _ in range(cfg['family_bootstrap_replicates']))
    return [draws[int(.025*len(draws))],draws[int(.975*len(draws))-1]]

def paired(groups,data,cfg):
    result={}
    for suite in ['all','known-eta','pure-X1','DTLX','MSC']:
        pairs=[v for key,v in groups.items() if all(m in v and 'metrics' in v[m] for m in EXE) and
            (suite=='all' or suite=='known-eta' and data[key[0] if isinstance(key,tuple) else key]['eta_true'] is not None or
             data[key[0] if isinstance(key,tuple) else key]['suite']==suite)]
        stats={}
        for name,get in [('eta_MAE',lambda r:r['eta_absolute_error']),('unrooted_RF',lambda r:r['metrics']['unrooted_rf_normalized']),
                         ('quartet_error',lambda r:r['metrics']['quartet_error']),('objective',lambda r:r['objective'])]:
            families=collections.defaultdict(list)
            for g in pairs:
                a,b=get(g['baseline']),get(g['reuse'])
                if a is not None and b is not None:families[g['baseline']['family']].append((a,b))
            if families:
                means=[(statistics.mean(x[0] for x in v),statistics.mean(x[1] for x in v)) for v in families.values()]
                delta=[b-a for a,b in means]
                stats[name]=dict(families=len(means),baseline=statistics.mean(a for a,b in means),reuse=statistics.mean(b for a,b in means),delta=statistics.mean(delta),CI95_delta=bootstrap(delta,cfg))
        result[suite]=dict(pairs=len(pairs),metrics=stats)
    return result

def analyze(base):
    cfg=frozen(base)['design'];data={d['id']:d for d in read(base/'datasets.json')};work=read(base/'equal-work-results.json');wall=read(base/'equal-time-results.json');kernel=read(base/'kernel-results.json')
    assert len(work)==2*len(data) and len(wall)==2*len(data)*cfg['wall_replicates']*len(cfg['wall_budgets_seconds'])
    groups=collections.defaultdict(dict);ratio=collections.defaultdict(list);exact=0
    for r in work:groups[r['dataset']][r['method']]=r
    for identifier,g in groups.items():
        if all(r['exit_code'] in [0,6] for r in g.values()):
            a,b=[read(Path(g[m]['folder'])/'aioi.run.json') for m in EXE]
            for key in ['model','scores','search','outputs','seed_diagnostics','dtlx_initialization']:assert a[key]==b[key],(identifier,key)
            assert scientific_diagnostics(a['parameter_diagnostics'])==scientific_diagnostics(b['parameter_diagnostics']),(identifier,'scientific_diagnostics')
            for suffix in ['gene_tree.nwk','search.jsonl']:assert (Path(g['baseline']['folder'])/('aioi.'+suffix)).read_bytes()==(Path(g['reuse']['folder'])/('aioi.'+suffix)).read_bytes()
            assert g['baseline']['exit_code']==g['reuse']['exit_code'];exact+=1
            ratio[g['baseline']['family']].append(math.log(g['reuse']['wall_seconds']/g['baseline']['wall_seconds']))
    family_ratio=[statistics.mean(v) for v in ratio.values()];interval=bootstrap(family_ratio,cfg)
    wgroups=collections.defaultdict(dict)
    for r in wall:wgroups[(r['dataset'],r['replicate'],r['budget_seconds'])][r['method']]=r
    counts=collections.Counter();paired_completed=[]
    for g in wgroups.values():
        if all(r['status']=='returned' for r in g.values()):
            a,b=g['baseline'],g['reuse'];counts['paired_returned']+=1
            for metric,get in [('objective',lambda r:r['objective']),('eta_error',lambda r:r['eta_absolute_error']),('RF',lambda r:r['metrics']['unrooted_rf_normalized']),('selected_cap',lambda r:r['selected_total_cap'])]:
                x,y=get(a),get(b)
                if x is not None and y is not None:counts[metric+('_up' if y>x else '_down' if y<x else '_same')]+=1
            paired_completed.append(b['completed_total_counted']-a['completed_total_counted'])
    kgroups=collections.defaultdict(dict);krows=[]
    for r in kernel:kgroups[r['case']][r['method']]=r
    for k in read(base/'kernels.json'):
        g=kgroups[k['id']];kr=dict(**k,status={m:r['status'] for m,r in g.items()})
        if all(r['exit_code']==0 for r in g.values()):
            a,b=[read(Path(g[m]['folder'])/'stdout.log') for m in EXE];assert a['checksum']==b['checksum'] and a['fit_total_evaluations']==b['fit_total_evaluations'],k['id']
            if k['mode']=='rate-fit':assert scientific_diagnostics(a['fit_diagnostics'])==scientific_diagnostics(b['fit_diagnostics']),k['id']
            assert a['root_total_evaluations']==b['root_total_evaluations'] and a['root_profile_states']==b['root_profile_states'],k['id']
            assert a['max_edge_log_error']<1e-7;ma=statistics.median(a['samples_seconds']);mb=statistics.median(b['samples_seconds'])
            kr.update(baseline_median=ma,reuse_median=mb,ratio=mb/ma,checksum=a['checksum'],max_edge_error=a['max_edge_log_error'],
                baseline_peak_RSS=a['peak_rss_bytes'],reuse_peak_RSS=b['peak_rss_bytes'],baseline_profile=a['profile'],reuse_profile=b['profile'])
        krows.append(kr)
    scales=[]
    if (base/'scale-results.json').exists():
        sg=collections.defaultdict(dict)
        for row in read(base/'scale-results.json'):sg[row['case']][row['method']]=row
        for c in read(base/'scales.json'):
            g=sg[c['id']];entry=dict(**c,status={m:r['status'] for m,r in g.items()},wall_seconds={m:r['wall_seconds'] for m,r in g.items()},process_peak_RSS={m:r['process_peak_rss_bytes'] for m,r in g.items()})
            if all(m in g and g[m]['exit_code'] in [0,6] for m in EXE):
                a,b=[read(Path(g[m]['folder'])/'aioi.run.json') for m in EXE]
                for key in ['model','scores','search','outputs','seed_diagnostics','dtlx_initialization']:assert a[key]==b[key],(c['id'],key)
                assert scientific_diagnostics(a['parameter_diagnostics'])==scientific_diagnostics(b['parameter_diagnostics']),c['id']
                for suffix in ['gene_tree.nwk','search.jsonl']:assert (Path(g['baseline']['folder'])/('aioi.'+suffix)).read_bytes()==(Path(g['reuse']['folder'])/('aioi.'+suffix)).read_bytes()
                entry.update(exact_state=True,search_evaluations=a['search']['evaluations'],total_counted=g['baseline']['total_counted'],eta=a['model']['eta'],scores=a['scores'])
            scales.append(entry)
    def memory_summary(grouped):
        deltas=collections.defaultdict(list);ratios=[];a=[];b=[]
        for g in grouped.values():
            if all(m in g and g[m]['process_peak_rss_bytes'] is not None for m in EXE):
                x,y=g['baseline']['process_peak_rss_bytes'],g['reuse']['process_peak_rss_bytes'];a.append(x);b.append(y);ratios.append(y/x)
                deltas[g['baseline']['family']].append((y-x)/1048576)
        return dict(pairs=len(a),baseline_median_MiB=statistics.median(a)/1048576,reuse_median_MiB=statistics.median(b)/1048576,median_ratio=statistics.median(ratios),family_mean_delta_MiB=statistics.mean(statistics.mean(v) for v in deltas.values()),CI95_family_delta_MiB=bootstrap([statistics.mean(v) for v in deltas.values()],cfg))
    result=dict(equal_work_memory=memory_summary(groups),equal_time_portfolio_memory=memory_summary(wgroups),memory_missing_children=sum(a['process_peak_rss_bytes'] is None for r in wall for a in r['attempts']),inputs=len(data),families=len({d['family'] for d in data.values()}),equal_work_runs=len(work),equal_work_statuses=dict(collections.Counter(r['status'] for r in work)),exact_state_pairs=exact,
        equal_work_paired_metrics=paired(groups,data,cfg),family_geometric_wall_ratio=math.exp(statistics.mean(family_ratio)),CI95_family_wall_ratio=[math.exp(v) for v in interval],
        median_pair_wall_ratio=statistics.median(g['reuse']['wall_seconds']/g['baseline']['wall_seconds'] for g in groups.values() if all('metrics' in r for r in g.values())),
        equal_time_portfolios=len(wall),equal_time_child_processes=sum(len(r['attempts']) for r in wall),equal_time_statuses=dict(collections.Counter(r['status'] for r in wall)),equal_time_paired_metrics=paired(wgroups,data,cfg),
        equal_time_paired_counts=dict(counts),equal_time_completed_trial_gain_mean=statistics.mean(paired_completed),maximum_wall_overrun=max(r['overrun_seconds'] for r in wall),
        wall_elapsed_by_method={m:dict(mean=statistics.mean(r['wall_seconds'] for r in wall if r['method']==m),maximum=max(r['wall_seconds'] for r in wall if r['method']==m)) for m in EXE},kernels=krows,scales=scales,
        limitations='Single host,1thread;12 truth-known+4 MSC families, two stochastic timing replicates, correlated eta/site prefixes. Prespecified restart portfolio, not native graceful time-limit/resume. Killed work charged but its in-progress incumbent unavailable. Operational cache counters differ by design; likelihood/parameters/logical evaluations unchanged. Fixed-work large trees do not certify complete1000-leaf inference or1000species/10000gene acceptance.')
    dump(base/'analysis.json',result);dump(base/'result-sha256.json',{str(p.relative_to(base)):sha(p) for p in base.rglob('*') if p.is_file() and p.name!='result-sha256.json'})
    print(json.dumps({k:v for k,v in result.items() if k not in ['kernels','equal_work_paired_metrics']},indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['setup','run','scale','analyze']);p.add_argument('--directory',type=Path,required=True);a=p.parse_args();globals()[a.phase](a.directory.resolve())
