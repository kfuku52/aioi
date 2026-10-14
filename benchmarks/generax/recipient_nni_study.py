"""Fresh frozen recipient/NNI exact-work/time/memory study, development only."""
import argparse, collections, copy, hashlib, json, math, os, platform, random, signal
import statistics, subprocess, tarfile, time
from pathlib import Path
import numpy as np
import msprime
from inside_reuse_study import undated_history, rename, newick, nested, forward_x1, jc_sequences, species_tree
from trees import parse, summary, nj_start
from conditions_metrics import metrics
from fair_compare import execute, read, dump, sha, host, engine, ENV
from final_aggregation_agreement import agreement
ROOT=Path(__file__).resolve().parents[2]
EXE={'baseline':ROOT/'build-directional-root/aioi','fast':ROOT/'build-recipient-nni/aioi'}
KERNEL=ROOT/'build-recipient-nni/aioi_recipient_nni_benchmark'
GENERATOR=ROOT/'build-inside-reuse/aioi_timing_benchmark'

def generate(base, design):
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

def setup(base):
    assert not base.exists(), 'Preserve earlier studies'
    base.mkdir(parents=True)
    design=dict(seed=2026122101,pure_families=4,DTLX_families=8,MSC_controls=4,eta=[0,.15,.3,.6],sites=[100,500],
                total_cap=60000,watchdog=60,wall_seconds=2.,wall_repeats=2,portfolio=[256,1024,4096,16384,65536,262144],cleanup=.02,
                scale_watchdog=60,root_search_cap=32,bootstrap_seed=2026122102,bootstrap_repeats=5000,return_modes=['modulo7-root-prefix32-fixed','modulo7-root-full1997-fixed','modulo7-fixed-tree-evaluate','modulo7-ML-cap1024'],return_alignment_replicates=3,return_deadline_seconds=60,score_tolerance=1e-7)
    files=sorted({ROOT/'AGENTS.md',ROOT/'AIOI_SPEC.md',ROOT/'CODEX_PROMPT.md',ROOT/'CMakeLists.txt',ROOT/'dependencies.lock.json',
                 *[p for folder in ['src','include','tests','schemas','benchmarks','cmake'] for p in (ROOT/folder).rglob('*')
                   if p.is_file() and p.suffix in ['.cpp','.hpp','.cmake','.py','.json'] and 'results' not in p.parts]})
    originals=[p for p in (ROOT/'aioi_codex_spec_v0.3.0').rglob('*') if p.is_file()]+[ROOT/'aioi_codex_spec_v0.3.0.zip']
    binaries=[*EXE.values(),KERNEL,GENERATOR,*[p for b in EXE.values() for p in (b.parent/'lib').glob('*') if p.is_file()]]
    old=read(ROOT/'benchmarks/results/directional-root-heldout/protocol.json')
    assert sha(EXE['baseline'])==old['binary_sha256']['build-directional-root/aioi']
    for name,h in old['binary_sha256'].items():assert sha(ROOT/name)==h,name
    protocol=dict(design=design,host=host(),engines={m:engine(p) for m,p in EXE.items()},
                  source_sha256={str(p.relative_to(ROOT)):sha(p) for p in files},
                  binary_sha256={str(p.relative_to(ROOT)):sha(p) for p in binaries},
                  original_sha256={str(p.relative_to(ROOT)):sha(p) for p in originals},
                  baseline_source='bc85f37 frozen build-directional-root; directed root F retention plus batched final verifier',
                  admission='Same metadata-only count6..24/observed_species>=4 DTLX admission; no discordance/outcome selection; new seed after native correctness. Scale cases with more species than genes use explicit balanced gene JC simulation and modulo7 mapping; other scales use frozen native generator.',
                  work='60000 total counted trials including <=28 diagnostics and1 independent dense final; unchanged search math/order/charges; final scores within1e-7, same tree/trace/fit states; resource bytes excluded explicitly.',
                  wall='Same2s ascending-cap restarts from identical NJ input. Startup/initialization/fits/search/verification/output/restarts/interruption charged. Only complete verified emitted output before deadline eligible; highest own objective, first tie. No native time-limit/resume or recovered killed incumbent.',
                  memory='External macOS time-l wait4 peak RSS including killed work. Kernels compare legacy/positive-exception recipients with direction reuse enabled in same new core; fresh processes, first paired warmup plus2 repeats; matched root likelihood evaluation counts and score tolerance1e-7; join/solve counts measured as implementation work; Root F retention FIFO128MiB/8192entries per scoped immutable graph, exact eta bits and rate generation; only visited directions. Ordered joins, X1 terms and solver tolerance unchanged; initialization and<=16species arithmetic unchanged, positive exceptions onlyafter setup for>=32species; final reference code independent. CLI root-only fixed32 prefix, branch-off, same data/verification;1000/1000 uses modulo7 mapping. Full1997-root return panel includes verification. NNI source+one candidate plus lazy unrefined move descriptors; SPR stays materialized. Not full ML convergence. Deep1000ladders retain512parser failure.',
                  uncertainty='Pair by input then average prefixes/repetitions within family;5000 family bootstrap. MSC eta truth undefined.')
    dump(base/'protocol.json',protocol)
    with tarfile.open(base/'source-snapshot.tar.gz','w:gz') as t:
        for p in files:t.add(p,arcname=str(p.relative_to(ROOT)))
    generate(base,design)
    scales=[]
    cases=[(50,g,shape) for g in [100,500,1000] for shape in ['balanced','ladder']]+[(8,1000,'balanced'),(100,100,'balanced'),(500,100,'balanced'),(1000,100,'balanced'),(1000,1000,'balanced')]
    for ns,ng,shape in cases:
        folder=base/'data'/f'scale-s{ns}-g{ng}-{shape}'
        if ns<=ng:
            subprocess.run([str(GENERATOR),'generate',str(ns),str(ng),'100',shape,'JC','1','off',str(design['seed']),str(folder)],check=True,capture_output=True,env=ENV)
        else:
            folder.mkdir(parents=True)
            labels=[f'S{i:04d}' for i in range(ns)];genes=[f'g{i:04d}' for i in range(ng)]
            (folder/'species.nwk').write_text(species_tree(labels,.1,shape)+'\n')
            gene=species_tree(genes,.1,shape);(folder/'gene.nwk').write_text(gene+'\n')
            (folder/'mapping.tsv').write_text('gene\tspecies\n'+''.join(f'{g}\t{labels[(i*7)%ns]}\n' for i,g in enumerate(genes)))
            (folder/'quality.tsv').write_text('species\tdetection_prob\n'+''.join(f'{s}\t{.75+.03*(i%8)}\n' for i,s in enumerate(labels)))
            seq=jc_sequences(nested(gene),100,np.random.default_rng(design['seed']+ns+ng))
            (folder/'alignment.fasta').write_text(''.join(f'>{g}\n{seq[g]}\n' for g in genes))
        if ns==ng==1000:
            from recipient_nni_returns import modulo7
            modulo7(folder)
        dump(folder/'rates.json',dict(duplication=.02,transfer=.01,loss=.3))
        scales.append(dict(id=f's{ns}-g{ng}-{shape}',species=ns,genes=ng,shape=shape,directory=str(folder)))
    dump(base/'scales.json',scales)
    from recipient_nni_returns import setup as setup_returns
    setup_returns(base)
    from recipient_nni_fresh import generate_dl
    generate_dl(base,design)
    dump(base/'input-sha256.json',{str(p.relative_to(base)):sha(p) for p in (base/'data').rglob('*') if p.is_file()})
    print(json.dumps(dict(stage='setup',inputs=104,families=16,scales=len(scales))),flush=True)

def frozen(base):
    protocol=read(base/'protocol.json')
    for kind in ['source_sha256','binary_sha256','original_sha256']:
        for name,h in protocol[kind].items():assert sha(ROOT/name)==h,name
    for name,h in read(base/'input-sha256.json').items():assert sha(base/name)==h,name
    return protocol['design']

def command(d,method,cap,folder,profile=False):
    args=[str(EXE[method]),'infer','--species-tree',str(Path(d['directory'])/'species.nwk'),'--gene-tree',d['initial'],
          '--alignment',d['alignment'],'--mapping',str(Path(d['directory'])/'mapping.tsv'),'--datatype','dna','--model','JC',
          '--parameter-mode','ml','--reconciliation','DTLX','--x-rate','auto','--root-search','all','--root-support','off',
          '--topology-moves','spr','--spr-radius','5','--candidate-refinements','24','--max-evaluations',str(cap-29),
          '--max-rounds','100','--threads','1','--seed','0','--prefix',str(folder/'aioi')]
    if profile:args+=['--profile-timing',str(folder/'timing.json')]
    return args

def state(folder,d,cap):
    v=read(folder/'aioi.run.json');count=v['search']['evaluations']+1+(v['parameter_diagnostics'] or {}).get('diagnostic_evaluations',0)
    assert count<=cap and v['runtime']['threads']==1 and v['model']['criterion']=='ml' and v['msc_eta'] is None and v['local_msc'] is None
    return dict(total_counted=count,eta=v['model']['eta'],objective=v['scores']['objective_value'],
                eta_absolute_error=abs(v['model']['eta']-d['eta_true']) if d['eta_true'] is not None else None,
                metrics=metrics(parse(Path(d['truth']).read_text()),parse((folder/'aioi.gene_tree.nwk').read_text())))

def run(base):
    cfg=frozen(base);data=read(base/'datasets.json');work=[];walls=[];kernels=[];scales=[]
    for i,d in enumerate(data):
        for m in (['baseline','fast'] if i%2==0 else ['fast','baseline']):
            folder=base/'equal-work'/d['id']/m
            if (folder/'result.json').exists():r=read(folder/'result.json')
            else:
                r=execute(command(d,m,cfg['total_cap'],folder),folder,time.perf_counter()+cfg['watchdog'])
                r.update(dataset=d['id'],family=d['family'],suite=d['suite'],method=m,total_cap=cfg['total_cap'])
                if r['exit_code'] in [0,6] and r['finished_before_deadline']:r.update(state(folder,d,cfg['total_cap']))
                dump(folder/'result.json',r)
            work.append(r);dump(base/'equal-work-results.json',work)
            print(json.dumps(dict(stage='work',dataset=d['id'],method=m,status=r['status'],seconds=r['wall_seconds'])),flush=True)
    for rep in range(cfg['wall_repeats']):
        for i,d in enumerate(data):
            for m in (['baseline','fast'] if (i+rep)%2==0 else ['fast','baseline']):
                folder=base/'equal-time'/str(rep)/d['id']/m
                if (folder/'result.json').exists():r=read(folder/'result.json')
                else:
                    assert not folder.exists();folder.mkdir(parents=True)
                    began=time.perf_counter();deadline=began+cfg['wall_seconds'];stop=deadline-cfg['cleanup'];attempts=[];best=None;best_score=-math.inf
                    for cap in cfg['portfolio']:
                        if time.perf_counter()>=stop:break
                        trial=folder/str(cap);a=execute(command(d,m,cap,trial),trial,stop);a['total_cap']=cap
                        eligible=a['exit_code'] in [0,6] and a['finished_before_deadline']
                        if eligible:
                            score=read(trial/'aioi.run.json')['scores']['objective_value'];eligible=score is not None and time.perf_counter()<deadline
                            if eligible and score>best_score:best=trial;best_score=score
                        a['eligible']=eligible;attempts.append(a)
                        if a['status']=='timeout' or a['exit_code'] not in [0,6] or a['exit_code']==0:break
                    elapsed=time.perf_counter()-began
                    r=dict(dataset=d['id'],family=d['family'],suite=d['suite'],method=m,replicate=rep,budget_seconds=cfg['wall_seconds'],
                           wall_seconds=elapsed,overrun_seconds=max(0,elapsed-cfg['wall_seconds']),attempts=attempts,
                           status='returned' if best else 'no_completed_result',selected_folder=str(best) if best else None,
                           process_peak_rss_bytes=max((a['process_peak_rss_bytes'] for a in attempts if a['process_peak_rss_bytes'] is not None),default=None),
                           memory_complete=all(a['process_peak_rss_bytes'] is not None for a in attempts))
                    if best:r.update(state(best,d,next(a['total_cap'] for a in attempts if a['folder']==str(best))))
                    dump(folder/'result.json',r)
                walls.append(r);dump(base/'equal-time-results.json',walls)
                print(json.dumps(dict(stage='wall',dataset=d['id'],method=m,rep=rep,status=r['status'],seconds=r['wall_seconds'])),flush=True)
    for rep in range(3):
        for i,(species,genes) in enumerate([(50,100),(100,100),(500,100),(1000,100),(50,1000),(1000,1000)]):
            case=f's{species}-g{genes}'
            for method in (['baseline','fast'] if (i+rep)%2==0 else ['fast','baseline']):
                folder=base/'kernels'/case/str(rep)/method
                if (folder/'result.json').exists():r=read(folder/'result.json')
                else:
                    args=[str(KERNEL),'legacy' if method=='baseline' else 'fast',str(species),str(genes),'32','0']
                    r=execute(args,folder,time.perf_counter()+60)
                    r.update(case=case,method=method,species=species,genes=genes,replicate=rep,warmup=rep==0)
                    if r['exit_code']==0:r['kernel']=json.loads((folder/'stdout.log').read_text())
                    dump(folder/'result.json',r)
                kernels.append(r);dump(base/'kernel-results.json',kernels)
                print(json.dumps(dict(stage='kernel',case=case,method=method,rep=rep,status=r['status'])),flush=True)
    for i,c in enumerate(read(base/'scales.json')):
        for m in (['baseline','fast'] if i%2==0 else ['fast','baseline']):
            folder=base/'scales'/c['id']/m
            if (folder/'result.json').exists():r=read(folder/'result.json')
            else:
                r=execute(scale_command(c,m,folder),folder,time.perf_counter()+cfg['scale_watchdog'])
                r.update(case=c['id'],species=c['species'],genes=c['genes'],shape=c['shape'],method=m)
                if r['exit_code'] in [0,6]:
                    a=read(folder/'aioi.run.json');assert a['search']['evaluations']<=cfg['root_search_cap'] and a['search']['branch_updates']==0
                    r.update(total_counted=a['search']['evaluations']+1,eta=a['model']['eta'],scores=a['scores'],search=a['search'])
                dump(folder/'result.json',r)
            scales.append(r);dump(base/'scale-results.json',scales)
            print(json.dumps(dict(stage='scale',case=c['id'],method=m,status=r['status'],seconds=r['wall_seconds'],rss=r['process_peak_rss_bytes'])),flush=True)
    frozen(base)

def scale_command(c,m,folder):
    d=Path(c['directory'])
    return [str(EXE[m]),'infer','--species-tree',str(d/'species.nwk'),'--gene-tree',str(d/'gene.nwk'),
            '--mapping',str(d/'mapping.tsv'),'--alignment',str(d/'alignment.fasta'),'--species-quality',str(d/'quality.tsv'),
            '--datatype','dna','--model','JC','--reconciliation','DTLX','--dtl-parameters',str(d/'rates.json'),
            '--parameter-mode','fixed','--x-rate','fixed:0.3','--branch-optimization','off','--root-search','all','--root-support','off',
            '--topology-moves','nni','--candidate-refinements','1','--max-evaluations','32','--max-rounds','1','--threads','1','--prefix',str(folder/'aioi')]

def old_scientific(v):
    return {k:v[k] for k in ['model','scores','search','outputs','seed_diagnostics','dtlx_initialization','parameter_diagnostics','root_support','local_msc','msc_eta']}

def analyze(base):
    cfg=frozen(base);checks=collections.Counter();work=read(base/'equal-work-results.json');walls=read(base/'equal-time-results.json')
    def group(rows,key):
        out=collections.defaultdict(dict)
        for r in rows:out[key(r)][r['method']]=r
        return out
    pairs=group(work,lambda r:r['dataset']);ratios=[];score_differences=[];resource_differences=[];family_ratio=collections.defaultdict(list)
    for identifier,p in pairs.items():
        a,b=[read(Path(p[m]['folder'])/'aioi.run.json') for m in ['baseline','fast']]
        score_differences.append(agreement(a,b));checks['exact_tree_trace_pairs']+=1
        assert p['baseline']['total_counted']==p['fast']['total_counted']
        resource_differences.append(dict(dataset=identifier,baseline=(a['parameter_diagnostics'] or {}).get('DTL_rate_cache_peak_accounted_bytes'),directional=(b['parameter_diagnostics'] or {}).get('DTL_rate_cache_peak_accounted_bytes')))
        for suffix in ['gene_tree.nwk','search.jsonl']:assert (Path(p['baseline']['folder'])/('aioi.'+suffix)).read_bytes()==(Path(p['fast']['folder'])/('aioi.'+suffix)).read_bytes(),identifier
        assert p['baseline']['metrics']==p['fast']['metrics'];checks['work_agreement_pairs']+=1
        ratio=p['fast']['wall_seconds']/p['baseline']['wall_seconds'];ratios.append(ratio);family_ratio[p['baseline']['family']].append(math.log(ratio))
    def bootstrap(values,geometric=False):
        samples=list(values);rng=random.Random(cfg['bootstrap_seed']);draws=sorted(statistics.mean(rng.choices(samples,k=len(samples))) for _ in range(cfg['bootstrap_repeats']))
        change=math.exp if geometric else lambda x:x
        return dict(mean=change(statistics.mean(samples)),ci95=[change(draws[124]),change(draws[4874])])
    wall_pairs=group(walls,lambda r:(r['dataset'],r['replicate']));family_delta=collections.defaultdict(lambda:collections.defaultdict(list));means={m:collections.defaultdict(lambda:collections.defaultdict(list)) for m in ['baseline','fast']}
    for _,p in wall_pairs.items():
        for m in ['baseline','fast']:
            r=p[m];checks['wall_portfolios']+=1
            assert r['status']=='returned' and r['memory_complete'] and r['overrun_seconds']==0
            eligible=[a for a in r['attempts'] if a['eligible']]
            winner=max(eligible,key=lambda a:read(Path(a['folder'])/'aioi.run.json')['scores']['objective_value'])
            assert winner['folder']==r['selected_folder'];checks['portfolio_selections']+=1
        for field in ['rf','eta','rss','seconds']:
            def value(r):return r['metrics']['unrooted_rf_normalized'] if field=='rf' else r['eta_absolute_error'] if field=='eta' else r['process_peak_rss_bytes']/2**20 if field=='rss' else r['wall_seconds']
            x,y=value(p['baseline']),value(p['fast'])
            if x is not None and y is not None:family_delta[field][p['baseline']['family']].append(y-x)
            for m in ['baseline','fast']:
                z=value(p[m])
                if z is not None:means[m][field][p[m]['family']].append(z)
    kernel=[]
    for case,p in group(read(base/'kernel-results.json'),lambda r:(r['case'],r['replicate'])).items():
        q=dict(case=case,rows=p)
        if all(r['exit_code']==0 for r in p.values()):
            a,b=[p[m]['kernel'] for m in ['baseline','fast']]
            for key in ['evaluations','root_limit']:assert a[key]==b[key],(case,key)
            for key in ['best_log_likelihood','sum_log_likelihood']:assert abs(a[key]-b[key])<=1e-7,(case,key)
            checks['kernel_agreement_pairs']+=1
            q.update(agrees=True,baseline_seconds=a['setup_seconds']+a['score_seconds'],positive_seconds=b['setup_seconds']+b['score_seconds'],
                     baseline_rss=p['baseline']['process_peak_rss_bytes'],positive_rss=p['fast']['process_peak_rss_bytes'])
        kernel.append(q)
    scales=[]
    for case,p in group(read(base/'scale-results.json'),lambda r:r['case']).items():
        q=dict(case=case,rows=p)
        if all(r['exit_code'] in [0,6] for r in p.values()):
            a,b=[read(Path(p[m]['folder'])/'aioi.run.json') for m in ['baseline','fast']]
            agreement(a,b);assert a['search']['root_candidates']>0
            assert (Path(p['baseline']['folder'])/'aioi.gene_tree.nwk').read_bytes()==(Path(p['fast']['folder'])/'aioi.gene_tree.nwk').read_bytes()
            from final_aggregation_agreement import numeric_agreement
            numeric_agreement([json.loads(x) for x in (Path(p['baseline']['folder'])/'aioi.search.jsonl').read_text().splitlines()],[json.loads(x) for x in (Path(p['fast']['folder'])/'aioi.search.jsonl').read_text().splitlines()])
            checks['scale_agreement_pairs']+=1;q['agrees']=True
        scales.append(q)
    result=dict(checks=dict(checks),maximum_score_difference=max(score_differences),resource_differences=resource_differences,work_statuses=dict(collections.Counter(r['status'] for r in work)),work_median_ratio=statistics.median(ratios),
                work_family_ratio=bootstrap([statistics.mean(v) for v in family_ratio.values()],True),
                wall_family_means={m:{k:statistics.mean(statistics.mean(v) for v in values.values()) for k,values in fields.items()} for m,fields in means.items()},
                wall_family_deltas={field:bootstrap([statistics.mean(v) for v in values.values()]) for field,values in family_delta.items()},
                kernels=kernel,scales=scales)
    dump(base/'analysis.json',result);print(json.dumps({k:v for k,v in result.items() if k not in ['kernels','scales']}),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['setup','run','analyze']);p.add_argument('directory',type=Path);o=p.parse_args()
    globals()[o.stage](o.directory.resolve())
