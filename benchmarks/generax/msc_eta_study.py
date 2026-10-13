"""Prespecified equal-total-budget eta-assistance calibration and heldout study."""
import argparse,copy,hashlib,importlib.metadata,json,os,platform,re,signal,subprocess,sys,tarfile,time
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
import msprime
from asymmetree import treeevolve as te
from asymmetree.utils.phylogenetic_trees import remove_planted_root
from generate import export
from dtlx_generate import undated_history,rename,newick,nested,forward_x1,jc_sequences
from msc_search_study import species_tree,random_start
from trees import parse,summary,nj_start
from conditions_metrics import metrics

ROOT=Path(__file__).resolve().parents[2];BASELINE=ROOT/'build-local-msc/aioi';CURRENT=ROOT/'build-msc-eta-v2/aioi'
ENV=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def frozen(base):
    p=json.loads((base/'protocol.json').read_text())
    for group in ['source_sha256','binary_sha256']:
        for name,h in p[group].items():assert sha(ROOT/name)==h,name
    for name,h in p['MLMSC_II']['source_sha256'].items():assert sha(Path(p['MLMSC_II']['path'])/name)==h,name
    if (base/'input-sha256.json').exists():
        for name,h in json.loads((base/'input-sha256.json').read_text()).items():assert sha(base/name)==h,name
    return p

def setup(base,development=False,calibration=None):
    assert not base.exists(),'preserve old cohorts';base.mkdir(parents=True)
    seed=2026102001 if development else 2026102301
    selected=16 if development else json.loads(calibration.read_text())['selected_strength']
    external=Path('/opt/benchmark/user/benchmark/import/.bench-deps/MLMSC-II')
    files=sorted({ROOT/'CMakeLists.txt',ROOT/'dependencies.lock.json',ROOT/'schemas/run.schema.json',*[p for d in ['src','include','cmake','tests','reference','benchmarks/generax'] for p in (ROOT/d).rglob('*') if p.is_file() and p.suffix in ['.cpp','.hpp','.cmake','.py','.json']]})
    binaries=[BASELINE,CURRENT,*[p for b in [BASELINE,CURRENT] for p in (b.parent/'lib').glob('*') if p.is_file()]]
    design=dict(seed=seed,development=development,pure_X1_families=2 if development else 4,DTLX_families=2 if development else 8,eta=[0,.15,.3,.6],sites=[100,500],starts=['NJ'] if development else ['NJ','random'],MSC_sizes=[] if development else [8,16,32],MSC_populations=[.05,.5],MSC_shapes=['balanced','ladder'],joint_replicates=0 if development else 3,total_counted_cap=200000,post_search_reserve=29,search_cap=199971,round_cap=100,time_cap=60,threads=1,prior_mean=1,windows=16,strength_grid=[0,4,16,64],selected_strength=selected)
    methods={'DTLX':dict(binary='baseline',mode='off',strength=None),'proposal':dict(binary='current',mode='proposal',strength=None)}
    if development:
        for strength in [4,16,64]:methods[f'regularized-{strength}']=dict(binary='current',mode='regularized',strength=strength)
    else:methods['regularized']=dict(binary='current',mode='regularized',strength=selected)
    protocol=dict(design=design,methods=methods,baseline_source_version='d758f49',host=platform.platform(),processor=subprocess.check_output(['/usr/sbin/sysctl','-n','machdep.cpu.brand_string'],text=True).strip(),
        eta_truth='Known generating X1 eta only in pure-X1/DTLX suites. MSC and joint model-mismatch suites have no identifiable X1 parameter truth; report descriptive eta only.',
        primary='Family-averaged paired eta MAE and normalized unrooted RF; all emitted partials retained; paired family bootstrap10000. Separate suites and generating eta strata.',
        selection_rule='Development X1/DTLX family eta MAE minimum among strengths0/4/16/64, with mean family RF <= archived baseline +.01; ties favor weakest strength. Strength0 is proposal-only, explicitly recorded. No heldout tuning.',
        budget='Identical 200000 counted evaluation allowance incl guide, search, final dense verification and conditional parameter diagnostics; reserve29 for <=28 parameter diagnostic evaluations plus1 final. Identical60s wall allowance,100 rounds per started search,1CPU thread. Evaluation types differ in unit cost; report end-to-end wall time and native CPU separately. Offline calibration cost is separately reported, not hidden in per-family speed.',
        guide='Fixed16 topology-derived windows; mean1 prior; eta seed from excess sequence-only soft discordance over MSC, scaled by single-edge surrogate; not an exact rooted X1 projection. Quadratic data-dependent empirical penalty, not likelihood/MAP/posterior.',
        sources_and_binary_frozen_before_generation=True,source_sha256={str(p.relative_to(ROOT)):sha(p) for p in files},binary_sha256={str(p.relative_to(ROOT)):sha(p) for p in binaries},
        versions={p:importlib.metadata.version(p) for p in ['numpy','scipy','msprime','asymmetree']},MLMSC_II=dict(path=str(external),commit=subprocess.check_output(['git','-C',str(external),'rev-parse','HEAD'],text=True).strip(),license='GPL3 external development simulator only',source_sha256={str(p.relative_to(external)):sha(p) for p in external.rglob('*.py')}),calibration_sha256=sha(calibration) if calibration else None)
    dump(base/'protocol.json',protocol)
    with tarfile.open(base/'source-snapshot.tar.gz','w:gz') as archive:
        for p in files:archive.add(p,arcname=str(p.relative_to(ROOT)))
    rows=[];families=[];attempts=[]
    def emit(fid,s,h,mapping,meta,etas):
        folder=base/'data'/fid;folder.mkdir(parents=True);(folder/'species.nwk').write_text(s+'\n');(folder/'H.nwk').write_text(newick(h)+'\n');(folder/'mapping.tsv').write_text('gene\tspecies\n'+''.join(f'{g}\t{sp}\n' for g,sp in sorted(mapping.items())));dump(folder/'history.json',meta);families.append(dict(family=fid,**meta))
        for ei,eta in enumerate(etas):
            drawseed=seed+len(families)*100000+ei*1000;blocks=[];g=forward_x1(h,eta,np.random.default_rng(drawseed),blocks) if eta is not None else copy.deepcopy(h)
            consumed=[v for block in blocks for v in [block['u'],block['v']]];assert len(consumed)==len(set(consumed));truth=folder/f'eta-{eta}.G.nwk';truth.write_text(newick(g)+'\n');dump(folder/f'eta-{eta}.x1.json',dict(eta=eta,blocks=blocks));seq=jc_sequences(g,500,np.random.default_rng(drawseed+123))
            for sites in design['sites']:
                short={g:s[:sites] for g,s in seq.items()};fa=folder/f'eta-{eta}.n{sites}.fasta';fa.write_text(''.join(f'>{g}\n{s}\n' for g,s in sorted(short.items())))
                for start in design['starts']:
                    gt=folder/f'eta-{eta}.n{sites}.{start}.nwk';gt.write_text(nj_start(short,drawseed+sites) if start=='NJ' else random_start(short,drawseed+555));rows.append(dict(id=f'{fid}-eta{eta}-n{sites}-{start}',family=fid,suite=meta['suite'],sites=sites,start=start,directory=str(folder),alignment=str(fa),initial=str(gt),truth=str(truth),eta_true=eta,genes=len(mapping),species=len(summary(parse(s))[0]),observed_species=len(set(mapping.values()))))
    for f in range(design['pure_X1_families']):
        n=8 if f%2==0 else 16;s=species_tree([f'S{i:02d}' for i in range(n)],.1,'balanced' if f%2==0 else 'ladder');h=nested(s);rng=np.random.default_rng(seed+f+90000)
        def lengths(node):
            node['length']=float(rng.uniform(.025,.15))*(.25 if node['children'] and f<2 else 1)
            for c in node['children']:lengths(c)
        lengths(h);mapping,old=rename(h);emit(f'pure-{f:02d}',s,h,mapping,dict(suite='pure-X1',generating_rates=[0,0,0],old_labels=old),design['eta'])
    for f in range(design['DTLX_families']):
        n=8 if f%2==0 else 16;s=species_tree([f'S{i:02d}' for i in range(n)],.1,'balanced' if f%2==0 else 'ladder');rates=[(.03,.01,.1),(.12,.06,.2),(.05,.2,.15),(.2,.1,.3)][f%4];rng=np.random.default_rng(seed+f+50000)
        for attempt in range(10000):
            try:h,events,origin=undated_history(s,rng,rates)
            except RuntimeError:attempts.append(dict(family=f,attempt=attempt,accepted=False,reason='event_cap'));continue
            if h and h['children']:
                mapping,old=rename(h)
                if 6<=len(mapping)<=24 and len(set(mapping.values()))>=4:attempts.append(dict(family=f,attempt=attempt,accepted=True));break
            attempts.append(dict(family=f,attempt=attempt,accepted=False,reason='copy_or_observed_species_count'))
        else:raise RuntimeError('DTLX selection exhausted')
        emit(f'dtlx-{f:02d}',s,h,mapping,dict(suite='DTLX',generating_rates=rates,origin=origin,events=events,old_labels=old),design['eta'])
    for n in design['MSC_sizes']:
        for population in design['MSC_populations']:
            for shape in design['MSC_shapes']:
                drawseed=seed+2000000+n*1000+int(population*1000)+(0 if shape=='balanced' else 1);s=species_tree([f'S{i:02d}' for i in range(n)],.1,shape);demography=msprime.Demography.from_species_tree(s,initial_size=population,generation_time=1,time_units='yr');samples={v['label']:1 for v in parse(s)[0] if not v['children']};sequence=msprime.sim_ancestry(samples=samples,demography=demography,ploidy=1,recombination_rate=0,sequence_length=1,random_seed=drawseed);labels={u:sequence.population(sequence.node(u).population).metadata['name'] for u in sequence.samples()};h=nested(sequence.first().as_newick(node_labels=labels))
                def scale(node):
                    node['length']*=.1
                    for c in node['children']:scale(c)
                scale(h);mapping,old=rename(h);fid=f'msc-s{n}-N{population}-{shape}';emit(fid,s,h,mapping,dict(suite='MSC',population=population,shape=shape,seed=drawseed,old_labels=old),[None]);sequence.dump(str(base/'data'/fid/'ancestry.trees'))
    for rate in [1,10]:
        for f in range(design['joint_replicates']):
            fid=f'joint-c{rate}-{f}';drawseed=seed+5000000+rate*100000+f*1000;np.random.seed(drawseed);st=remove_planted_root(te.species_tree_n_age(8,1,model='yule'),inplace=False)
            for i,node in enumerate(st.leaves()):node.label='ABCDEFGH'[i]
            s=export(st).strip();folder=base/'simulation'/fid;folder.mkdir(parents=True);sp=folder/'species.nwk';sp.write_text(s+'\n');dtl=.05 if f==0 else .2
            for attempt in range(100):
                trial=folder/f'attempt-{attempt}';trial.mkdir();command=[sys.executable,str(ROOT/'benchmarks/generax/mlmsc_compat.py'),str(external/'MLMSC.py'),'-i',str(sp),'-s',str(drawseed+attempt),'-c',str(rate),'-d',str(dtl),'-t',str(dtl),'-l',str(dtl),'-u','1','-r','0','-h','1'];dump(trial/'command.json',command);r=subprocess.run(command,cwd=trial,env=ENV,capture_output=True,text=True,timeout=60);(trial/'stdout.log').write_text(r.stdout);(trial/'stderr.log').write_text(r.stderr);assert r.returncode==0,r.stderr
                try:
                    paths=list((trial/'output').glob('gene_tree_*.newick'));assert len(paths)==1;h=nested(paths[0].read_text().strip());mapping={};old={}
                    def relabel(node):
                        if not node['children']:gene=f'g{len(mapping):03d}';old[gene]=node['label'];mapping[gene]=node['label'];assert node['label'] in 'ABCDEFGH';node['label']=gene
                        node['length']*=.15
                        for c in node['children']:relabel(c)
                    relabel(h);assert 6<=len(mapping)<=24 and len(set(mapping.values()))>=4
                except (AssertionError,ValueError,IndexError):attempts.append(dict(family=fid,attempt=attempt,accepted=False,reason='copy_or_species_count'));continue
                attempts.append(dict(family=fid,attempt=attempt,accepted=True));break
            else:raise RuntimeError('Joint generator selection exhausted; do not silently omit suite')
            emit(fid,s,h,mapping,dict(suite='MLMSC-II',coalescent_rate=rate,timed_DTL_rate=dtl,old_labels=old,seed=drawseed,attempt=attempt),[None])
    dump(base/'datasets.json',rows);dump(base/'generation.json',dict(families=families,attempts=attempts,selection='Only copy6..24/observed_species>=4 for DTLX/joint; no discordance/eta/outcome selection. Pure/MSC unselected.'))
    dump(base/'input-sha256.json',{str(p.relative_to(base)):sha(p) for p in base.rglob('*') if p.is_file() and p.name!='input-sha256.json'});frozen(base);print(json.dumps(dict(families=len(families),inputs=len(rows),runs=len(rows)*len(methods))))

def run(base):
    protocol=frozen(base);cfg=protocol['design'];rows=[]
    for i,d in enumerate(json.loads((base/'datasets.json').read_text())):
        methods=list(protocol['methods']);k=i%len(methods);methods=methods[k:]+methods[:k]
        for method in methods:
            folder=base/'runs'/d['id']/method
            if (folder/'result.json').exists():rows.append(json.loads((folder/'result.json').read_text()));continue
            assert not folder.exists(),'inspect interrupted run';folder.mkdir(parents=True);m=protocol['methods'][method];exe=BASELINE if m['binary']=='baseline' else CURRENT
            command=[str(exe),'infer','--species-tree',str(Path(d['directory'])/'species.nwk'),'--gene-tree',d['initial'],'--alignment',d['alignment'],'--mapping',str(Path(d['directory'])/'mapping.tsv'),'--datatype','dna','--model','JC','--parameter-mode','ml','--reconciliation','DTLX','--x-rate','auto','--root-search','all','--root-support','off','--topology-moves','spr','--spr-radius','5','--candidate-refinements','24','--max-evaluations',str(cfg['search_cap']),'--max-rounds',str(cfg['round_cap']),'--threads','1','--seed','0','--prefix',str(folder/'aioi')]
            if m['mode']!='off':command+=['--msc-eta',m['mode'],'--local-msc-mean','1','--local-msc-windows','16']
            if m['strength'] is not None:command+=['--msc-eta-strength',str(m['strength'])]
            dump(folder/'command.json',command);started=time.perf_counter();expired=False
            process=subprocess.Popen(['/usr/bin/time','-l',*command],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=ENV,start_new_session=True)
            # PIPE + communicate uses readiness/EOF events, avoiding wait()'s
            # timeout polling quantization for sub-second timing pairs.
            try:out,err=process.communicate(timeout=cfg['time_cap']);code=process.returncode
            except subprocess.TimeoutExpired:expired=True;os.killpg(process.pid,signal.SIGKILL);out,err=process.communicate();code=process.returncode
            (folder/'stdout.log').write_text(out);(folder/'stderr.log').write_text(err)
            elapsed=time.perf_counter()-started;row=dict(dataset=d['id'],family=d['family'],suite=d['suite'],sites=d['sites'],start=d['start'],eta_true=d['eta_true'],genes=d['genes'],species=d['species'],method=method,status='timeout' if expired else 'success' if code==0 else 'partial' if code==6 else 'failed',exit_code=code,wall_seconds=elapsed,output_directory=str(folder))
            timing=re.search(r'([.\d]+)\s+real\s+([.\d]+)\s+user\s+([.\d]+)\s+sys',err)
            if timing:row['cpu_seconds']=float(timing[2])+float(timing[3])
            if code in [0,6]:
                record=json.loads((folder/'aioi.run.json').read_text());tree=folder/'aioi.gene_tree.nwk';diagnostic=record['parameter_diagnostics']['diagnostic_evaluations'];total=record['search']['evaluations']+1+diagnostic;assert total<=cfg['total_counted_cap'] and diagnostic<=28
                row.update(tree_path=str(tree),metrics=metrics(parse(Path(d['truth']).read_text()),parse(tree.read_text())),scores=record['scores'],estimated_model=record['model'],search=record['search'],total_counted_evaluations=total,post_search_evaluations=1+diagnostic,eta_true=d['eta_true'],eta_absolute_error=abs(record['model']['eta']-d['eta_true']) if d['eta_true'] is not None else None,eta_squared_error=(record['model']['eta']-d['eta_true'])**2 if d['eta_true'] is not None else None,eta_bias=record['model']['eta']-d['eta_true'] if d['eta_true'] is not None else None,peak_rss_bytes=record['runtime']['peak_rss_bytes'],native_seconds=record['runtime']['seconds'],local_profile_seconds=record.get('local_msc_profile_seconds',0),msc_eta=record.get('msc_eta'))
            dump(folder/'result.json',row);rows.append(row);dump(base/'results.json',rows);print(json.dumps({k:row[k] for k in ['dataset','method','status','wall_seconds']}),flush=True)
    frozen(base)

def calibrate(base):
    cfg=frozen(base)['design'];assert cfg['development'];rows=json.loads((base/'results.json').read_text());scores=[]
    def mean(method,field):
        family=defaultdict(list)
        for r in rows:
            if r['method']==method and 'metrics' in r:family[r['family']].append(r['metrics']['unrooted_rf_normalized'] if field=='RF' else r['eta_absolute_error'])
        assert len(family)==cfg['pure_X1_families']+cfg['DTLX_families'];return float(np.mean([np.mean(v) for v in family.values()]))
    assert all('metrics' in r for r in rows),'Calibration incomplete; retain failed cases and investigate rather than select among survivors'
    baseline_rf=mean('DTLX','RF')
    for strength,method in [(0,'proposal'),(4,'regularized-4'),(16,'regularized-16'),(64,'regularized-64')]:scores.append(dict(strength=strength,eta_MAE=mean(method,'eta'),mean_RF=mean(method,'RF'),passes_RF_guard=mean(method,'RF')<=baseline_rf+.01))
    eligible=[r for r in scores if r['passes_RF_guard']];assert eligible,'No strength passes guard; preserve results and report limitation rather than silently reverting.'
    selected=min(eligible,key=lambda r:(r['eta_MAE'],r['strength']));result=dict(selected_strength=selected['strength'],rule='Family eta MAE minimum with RF <= baseline +.01; lower strength on exact tie.',scores=scores,baseline_eta_MAE=mean('DTLX','eta'),baseline_RF=baseline_rf,total_offline_runs=len(rows),total_offline_wall_seconds=sum(r['wall_seconds'] for r in rows),development_seed=cfg['seed'],protocol_sha256=sha(base/'protocol.json'),source_binary_hashes_verified=True)
    dump(base/'calibration.json',result);print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['setup','run','calibrate']);p.add_argument('--directory',type=Path,required=True);p.add_argument('--development',action='store_true');p.add_argument('--calibration',type=Path);o=p.parse_args();base=o.directory.resolve()
    if o.phase=='setup':
        assert o.development or o.calibration is not None;setup(base,o.development,o.calibration)
    elif o.phase=='run':run(base)
    else:calibrate(base)
