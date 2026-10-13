"""Frozen, serial profiling/scaling study. Standard-library-only development tool."""
import argparse, collections, hashlib, json, math, os, platform, random, re, signal
import statistics, subprocess, tarfile, time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
CURRENT=ROOT/'build-timing/aioi'
BASELINE=ROOT/'build-dtlx-reuse-final/aioi'
KERNEL=ROOT/'build-timing/aioi_timing_benchmark'
ENV=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def dump(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
def read(path):return json.loads(path.read_text())
def check(base):
    p=read(base/'protocol.json')
    for key in ['source_sha256','binary_sha256','input_sha256','original_bundle_sha256']:
        for name,h in p[key].items():assert sha(ROOT/name)==h,name
    return p

def setup(base):
    assert not base.exists(),'preserve earlier study';base.mkdir(parents=True)
    archived=read(ROOT/'benchmarks/results/dtlx-reuse-heldout-final/datasets.json')
    inputs=[]
    for d in archived:
        if d['start']!='NJ' or d['eta_true'] not in [None,0,.3]:continue
        inputs.append(dict(d,cohort='archived-performance',model='JC',search_cap=199971,total_cap=200000,time_cap=60,rounds=100))
    assert len(inputs)==84 and len({d['family'] for d in inputs})==30
    scale=[];seed=2026101301
    pairs=[(8,16),(32,32),(50,100),(128,128),(128,1000),(256,256),(512,512),(1000,1000)]
    kernels=[]
    for ns,ng in pairs:
        repeats=5 if ng<=128 else 3 if ng<=256 else 2
        for shape in ['balanced','ladder']:
            for mode in ['rates','evaluate']:
                kernels.append(dict(id=f'{mode}-s{ns}-g{ng}-{shape}',mode=mode,species=ns,genes=ng,sites=100,shape=shape,model='JC',repeats=repeats,seed=seed,time_cap=60))
            for sites in [100,500]:
                kernels.append(dict(id=f'branches-s{ns}-g{ng}-n{sites}-{shape}-JC',mode='branches',species=ns,genes=ng,sites=sites,shape=shape,model='JC',repeats=repeats,seed=seed,time_cap=60))
            if (ns,ng) in [(50,100),(128,128)]:
                kernels.append(dict(id=f'branches-s{ns}-g{ng}-n500-{shape}-GTRG4',mode='branches',species=ns,genes=ng,sites=500,shape=shape,model='GTR+G4',repeats=repeats,seed=seed,time_cap=60))
            if ns>=32:
                conditions=[('JC',100)]
                if ns<=128 and ng<=128:conditions.append(('GTR+G4',500))
                for model,sites in conditions:
                    identifier=f'scale-s{ns}-g{ng}-n{sites}-{shape}-{model.replace("+","")}'
                    folder=base/'data'/identifier
                    subprocess.run([str(KERNEL),'generate',str(ns),str(ng),str(sites),shape,model,'1','off',str(seed),str(folder)],check=True,stdout=subprocess.DEVNULL,env=ENV)
                    scale.append(dict(id=identifier,family=identifier,suite='fixed-shape-performance',cohort='scaling-inference',model=model,sites=sites,shape=shape,genes=ng,species=ns,directory=str(folder),alignment=str(folder/'alignment.fasta'),initial=str(folder/'gene.nwk'),quality=str(folder/'quality.tsv'),search_cap=19971,total_cap=20000,time_cap=30,rounds=10))
    inputs+=scale;dump(base/'datasets.json',inputs);dump(base/'kernels.json',kernels)
    files=sorted({ROOT/'AGENTS.md',ROOT/'AIOI_SPEC.md',ROOT/'CODEX_PROMPT.md',ROOT/'CMakeLists.txt',ROOT/'dependencies.lock.json',ROOT/'benchmarks/timing_scaling.cpp',Path(__file__).resolve(),*[p for directory in ['src','include','cmake','tests','reference','schemas'] for p in (ROOT/directory).rglob('*') if p.is_file() and p.suffix in ['.cpp','.hpp','.cmake','.py','.json']]})
    binaries=[CURRENT,BASELINE,KERNEL,*[p for exe in [CURRENT,BASELINE] for p in (exe.parent/'lib').glob('*') if p.is_file()]]
    source={str(p.relative_to(ROOT)):sha(p) for p in files}
    with tarfile.open(base/'source-snapshot.tar.gz','w:gz') as tar:
        for p in files:tar.add(p,arcname=str(p.relative_to(ROOT)))
    input_paths={Path(d['alignment']) for d in inputs}|{Path(d['initial']) for d in inputs}|{Path(d['directory'])/'species.nwk' for d in inputs}|{Path(d['directory'])/'mapping.tsv' for d in inputs}|{Path(d['quality']) for d in inputs if 'quality' in d}
    originals={str(p.relative_to(ROOT)):sha(p) for p in (ROOT/'aioi_codex_spec_v0.3.0').rglob('*') if p.is_file()}
    for p in [ROOT/'aioi_codex_spec_v0.3.0.zip',ROOT/'docs/original_bundle.sha256']:
        if p.exists():originals[str(p.relative_to(ROOT))]=sha(p)
    protocol=dict(date='2026-10-13',seed=seed,baseline_source_version='087d5fd',host=platform.platform(),processor=subprocess.check_output(['/usr/sbin/sysctl','-n','machdep.cpu.brand_string'],text=True).strip(),source_sha256=source,binary_sha256={str(p.relative_to(ROOT)):sha(p) for p in binaries},input_sha256={str(p.relative_to(ROOT)):sha(p) for p in sorted(input_paths)},original_bundle_sha256=originals,
        design=dict(archived_inputs=84,archived_families=30,scaling_inputs=len(scale),kernel_cases=len(kernels),kernel_warmups=1,serial=True,method_order='rotated per input/case',threads=1),
        scope='Profiling/engineering evidence, no new accuracy superiority claim. Archived 30-family subset selected by fixed start/eta/site metadata only, never by result. Native scaling inputs simulate sequence evolution on a supplied fixed topology, not a DTLX genealogy.',
        budget='Archived inference:200000 total evaluations including<=28 diagnostics+1 verification,60s process cap. Scaling inference:20000 total,30s cap. Both use SPR5/K24/all roots. Fixed-work kernels:60s cap; repeats depend only on size. Cache-hit trials remain charged.',
        timing='External wall includes process startup/exit and normal outputs; CPU from time -l has0.01s resolution. Opt-in sidecar includes CLI entry through normal output, excludes teardown and sidecar IO. Inclusive phases overlap; exclusive sum partitions run window. Disabled-path overhead assessed against frozen087d5fd; enabled overhead assessed against current disabled.',
        interpretation='Compare branch_optimization versus dtl_parameter_fit inclusive fractions: these scopes do not nest in each other. Inspect edge_prepare/native_prepare/edge_outside and dtl_certificate separately. No sum of overlapping inclusive times. Partial/failed/timeout/missing outputs retained. Large fixed-work completion is not complete inference support.')
    dump(base/'protocol.json',protocol);print(json.dumps(protocol['design']),flush=True)

def execute(command,folder,cap):
    assert not folder.exists(),'inspect interrupted run directory before continuing';folder.mkdir(parents=True)
    dump(folder/'command.json',command);begun=time.perf_counter();expired=False
    process=subprocess.Popen(['/usr/bin/time','-l',*command],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=ENV,start_new_session=True)
    try:out,err=process.communicate(timeout=cap)
    except subprocess.TimeoutExpired:
        expired=True;os.killpg(process.pid,signal.SIGKILL);out,err=process.communicate()
    elapsed=time.perf_counter()-begun
    (folder/'stdout.log').write_text(out);(folder/'stderr.log').write_text(err)
    code=process.returncode;row=dict(status='timeout' if expired else 'success' if code==0 else 'partial' if code==6 else 'failed',exit_code=code,wall_seconds=elapsed,folder=str(folder),reason=err.splitlines()[0] if code not in [0,6] and err.splitlines() else None)
    m=re.search(r'([.\d]+)\s+real\s+([.\d]+)\s+user\s+([.\d]+)\s+sys',err)
    if m:row['cpu_seconds']=float(m[2])+float(m[3])
    m=re.search(r'(\d+)\s+maximum resident set size',err)
    if m:row['peak_rss_bytes']=int(m[1])
    return row

def run(base):
    check(base);rows=[]
    for i,d in enumerate(read(base/'datasets.json')):
        methods=['baseline','off','on'];methods=methods[i%3:]+methods[:i%3]
        for method in methods:
            folder=base/'inference'/d['id']/method
            if (folder/'result.json').exists():row=read(folder/'result.json')
            else:
                command=[str(BASELINE if method=='baseline' else CURRENT),'infer','--species-tree',str(Path(d['directory'])/'species.nwk'),'--gene-tree',d['initial'],'--alignment',d['alignment'],'--mapping',str(Path(d['directory'])/'mapping.tsv'),'--datatype','dna','--model',d['model'],'--parameter-mode','ml','--reconciliation','DTLX','--x-rate','auto','--root-search','all','--root-support','off','--topology-moves','spr','--spr-radius','5','--candidate-refinements','24','--max-evaluations',str(d['search_cap']),'--max-rounds',str(d['rounds']),'--threads','1','--seed','0','--prefix',str(folder/'aioi')]
                if 'quality' in d:command+=['--species-quality',d['quality']]
                if method=='on':command+=['--profile-timing',str(folder/'timing.json')]
                row=execute(command,folder,d['time_cap']);row.update(dataset=d['id'],family=d['family'],cohort=d['cohort'],species=d['species'],genes=d['genes'],sites=d['sites'],model=d['model'],method=method)
                if row['exit_code'] in [0,6]:
                    record=read(folder/'aioi.run.json');total=record['search']['evaluations']+1+record['parameter_diagnostics']['diagnostic_evaluations'];assert total<=d['total_cap'];row['total_counted']=total
                dump(folder/'result.json',row)
            rows.append(row);dump(base/'inference-results.json',rows);print(json.dumps({k:row[k] for k in ['dataset','method','status','wall_seconds']}),flush=True)
    for i,d in enumerate(read(base/'kernels.json')):
        for method in (['off','on'] if i%2==0 else ['on','off']):
            folder=base/'kernels'/d['id']/method
            if (folder/'result.json').exists():row=read(folder/'result.json')
            else:
                command=[str(KERNEL),d['mode'],str(d['species']),str(d['genes']),str(d['sites']),d['shape'],d['model'],str(d['repeats']),method,str(d['seed'])]
                row=execute(command,folder,d['time_cap']);row.update(case=d['id'],method=method,**{k:d[k] for k in ['mode','species','genes','sites','shape','model']});dump(folder/'result.json',row)
            print(json.dumps({k:row[k] for k in ['case','method','status','wall_seconds']}),flush=True)
    check(base)

def profile_check(p):
    assert p['enabled'] and p['threads']==1 and p['scope']=='all_generations_in_this_session'
    phases=p['phases'];total=phases['run']['inclusive_seconds'];exclusive=sum(v['exclusive_seconds'] for v in phases.values())
    assert abs(total-exclusive)<1e-9*max(1,total),(total,exclusive)
    for v in phases.values():assert 0<=v['exclusive_seconds']<=v['inclusive_seconds']+1e-12 and v['unwound_calls']<=v['calls']
    assert phases['dtl_backend']['calls']>=p['counters']['dtl_backends_completed']
    return total
def bootstrap(values):
    rng=random.Random(2026101302);n=len(values)
    draws=sorted(statistics.mean(values[rng.randrange(n)] for _ in range(n)) for _ in range(5000))
    return [draws[124],draws[4874]]

def analyze(base):
    protocol=check(base);rows=read(base/'inference-results.json');pairs=collections.defaultdict(dict)
    assert len(rows)==3*len(read(base/'datasets.json')),'missing inference runs'
    for row in rows:pairs[row['dataset']][row['method']]=row
    checks=profiles=0;fractions=collections.defaultdict(list);overhead=collections.defaultdict(list);details=[];records={};phase_sum=collections.Counter()
    for identifier,group in pairs.items():
        for method,row in group.items():
            folder=Path(row['folder'])
            if row['exit_code'] in [0,6]:records[(identifier,method)]=read(folder/'aioi.run.json')
        for a,b in [('baseline','off'),('off','on')]:
            if (identifier,a) in records and (identifier,b) in records:
                ra,rb=records[identifier,a],records[identifier,b]
                for key in ['model','scores','search','outputs','parameter_diagnostics','dtlx_initialization','seed_diagnostics']:assert ra[key]==rb[key],(identifier,a,b,key)
                assert (Path(group[a]['folder'])/'aioi.search.jsonl').read_bytes()==(Path(group[b]['folder'])/'aioi.search.jsonl').read_bytes()
                assert group[a]['exit_code']==group[b]['exit_code'];checks+=1
                if group[a]['cohort']=='archived-performance':overhead[a+'_'+b].append(group[b]['wall_seconds']/group[a]['wall_seconds'])
        row=group.get('on')
        if row and row['exit_code'] in [0,6]:
            p=read(Path(row['folder'])/'timing.json');total=profile_check(p);profiles+=1
            branch=p['phases']['branch_optimization']['inclusive_seconds']/total;rate=p['phases']['dtl_parameter_fit']['inclusive_seconds']/total
            details.append(dict(dataset=identifier,cohort=row['cohort'],species=row['species'],genes=row['genes'],sites=row['sites'],model=row['model'],branch_fraction=branch,rate_fraction=rate,certificate_fraction=p['phases']['dtl_certificate']['inclusive_seconds']/total,profile_seconds=total,counters=p['counters']))
            if row['cohort']=='archived-performance':
                fractions[row['family']].append((branch,rate))
                for name,value in p['phases'].items():phase_sum[name]+=value['exclusive_seconds']
    family=[tuple(statistics.mean(v[i] for v in values) for i in range(2)) for values in fractions.values()]
    kernel_rows=[];kernel_checks=0;max_edge_error=0
    for d in read(base/'kernels.json'):
        group={m:read(base/'kernels'/d['id']/m/'result.json') for m in ['off','on']}
        a=b=None
        if all(r['exit_code']==0 for r in group.values()):
            a=read(Path(group['off']['folder'])/'stdout.log');b=read(Path(group['on']['folder'])/'stdout.log')
            assert a['checksum']==b['checksum'] and a['max_edge_log_error']==b['max_edge_log_error'];profile_check(b['profile']);kernel_checks+=1
            max_edge_error=max(max_edge_error,b['max_edge_log_error'])
        kernel_rows.append(dict(**d,statuses={m:r['status'] for m,r in group.items()},off_median=statistics.median(a['samples_seconds']) if a else None,on_median=statistics.median(b['samples_seconds']) if b else None,on_off_ratio=statistics.median(b['samples_seconds'])/statistics.median(a['samples_seconds']) if a else None,profile=b['profile'] if b else None,peak_rss=group['on'].get('peak_rss_bytes')))
    result=dict(design=protocol['design'],inference_runs=len(rows),statuses=dict(collections.Counter(r['status'] for r in rows)),incomplete_inference=[r for r in rows if r['exit_code'] not in [0,6]],inference_state_pair_checks=checks,completed_profiles=profiles,kernel_pair_checks=kernel_checks,kernel_max_edge_log_error=max_edge_error,
        archived_family_mean_branch_fraction=statistics.mean(v[0] for v in family),archived_family_mean_rate_fraction=statistics.mean(v[1] for v in family),CI95_branch_minus_rate_fraction=bootstrap([b-r for b,r in family]),
        archived_exclusive_seconds=dict(phase_sum),overhead={k:dict(median_ratio=statistics.median(v),pairs=len(v)) for k,v in overhead.items()},inference_profile_details=details,kernels=kernel_rows,
        limitations='Serial single-host profiling, archived performance subset and fixed-shape scaling inputs; no new accuracy superiority, full1000-leaf or1000species/10000gene acceptance claim. Timeouts and incomplete pairs retained; profiles exist only for returned CLI results.')
    dump(base/'analysis.json',result);dump(base/'result-sha256.json',{str(p.relative_to(base)):sha(p) for p in base.rglob('*') if p.is_file() and p.name!='result-sha256.json' and p.suffix!='.gz'})
    print(json.dumps({k:result[k] for k in ['inference_runs','statuses','inference_state_pair_checks','completed_profiles','kernel_pair_checks','kernel_max_edge_log_error','archived_family_mean_branch_fraction','archived_family_mean_rate_fraction','CI95_branch_minus_rate_fraction','overhead']},indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('phase',choices=['setup','run','analyze']);parser.add_argument('--directory',type=Path,required=True);args=parser.parse_args();globals()[args.phase](args.directory.resolve())
