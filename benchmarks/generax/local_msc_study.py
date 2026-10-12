"""Frozen paired comparison of archived DTLX and local-MSC candidate selection.

External MLMSC-II remains an isolated development simulator. Neither its code
nor Python is called by native inference. Development and heldout seeds differ.
"""
import argparse,copy,hashlib,importlib.metadata,json,math,os,signal,subprocess,sys,tarfile,time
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

ROOT=Path(__file__).resolve().parents[2]
BASELINE=ROOT/'build-coalescent/aioi'
CURRENT=ROOT/'build-local-msc/aioi'
ENV=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def source_files():
    files={ROOT/'CMakeLists.txt',ROOT/'dependencies.lock.json',Path(__file__),ROOT/'benchmarks/generax/local_msc_verify.py',ROOT/'benchmarks/generax/dtlx_generate.py',ROOT/'benchmarks/generax/trees.py',ROOT/'benchmarks/generax/conditions_metrics.py',ROOT/'benchmarks/generax/msc_search_study.py',ROOT/'benchmarks/generax/mlmsc_compat.py'}
    files|={p for d in ['src','include','cmake','tests'] for p in (ROOT/d).rglob('*') if p.is_file()};return sorted(files)
def frozen(base):
    p=json.loads((base/'evaluation-protocol.json').read_text())
    for name,h in p['source_sha256'].items():assert sha(ROOT/name)==h,name
    for name,h in p['binary_sha256'].items():assert sha(ROOT/name)==h,name
    for name,h in p['MLMSC_II']['source_sha256'].items():assert sha(Path(p['MLMSC_II']['path'])/name)==h,name
    if (base/'input-sha256.json').exists():
        for name,h in json.loads((base/'input-sha256.json').read_text()).items():assert sha(base/name)==h,name
    return p

def setup(base,development=False):
    assert not base.exists(),'preserve old cohorts';base.mkdir(parents=True)
    external=ROOT/'.bench-deps/MLMSC-II'
    if not external.exists():external=Path('/opt/benchmark/user/benchmark/import/.bench-deps/MLMSC-II')
    files=source_files()
    seed=2026101801 if development else 2026101701
    cfg=dict(seed=seed,development=development,x1_families=2 if development else 8,
             MSC_sizes=[8] if development else [8,16,32],MSC_populations=[.05,.5],
             MSC_shapes=['balanced'] if development else ['balanced','ladder'],
             joint_families_per_coalescent_rate=1 if development else 3,joint_coalescent_rates=[1,10],
             sites=[100,500],starts=['NJ','random'],eta=[0,.3],time_cap=20 if development else 60,
             evaluation_cap=30000 if development else 200000,round_cap=20 if development else 100,
             local_prior_mean=1,local_windows=16,threads=1)
    binaries=[BASELINE,CURRENT,*[p for folder in [BASELINE.parent/'lib',CURRENT.parent/'lib'] for p in folder.glob('*') if p.is_file()]]
    protocol=dict(design=cfg,methods=['DTLX','DTLX_localMSC'],baseline_source_version='9793b0f',
                  criterion='Unchanged log_sequence + log_summed_DTLX; no MSC score added; lambda=0.',
                  selection='Replace exploratory4 by top4 normalized quartet-profile guide; jointK/sequence4/reconciliation4 and stall rescue retained.',
                  profile_cost='Selection profiles charged to common cap, <=min(8192,cap/10); fixed profile cap96 per topology; all wall costs included.',
                  truth='Observed genealogy G; latent H/X events are separate.',
                  unknown_branches='Only species topology used. Effective quartet coalescent edge Exp(mean1), independent of generating lengths.',
                  copy_selection='X/joint: binary6..24 genes, >=4 observed species; all attempts recorded. MSC unselected draws. No realized-discordance selection.',
                  primary='Paired unrooted RF by suite; family means across starts/sites/eta, 10000 paired family bootstrap draws; partial outputs retained.',
                  secondary=['end-to-end wall ratios and RSS','objective differences','root/quartet accuracy','eta MAE only in X1','positive transfer propensity under trueT0, not event detection','completion and evaluation counts'],
                  timing='Serial rotated method order, same host/CPU, one thread. Timeouts/missing outputs retained without imputed RF.',
                  source_sha256={str(p.relative_to(ROOT)):sha(p) for p in files},binary_sha256={str(p.relative_to(ROOT)):sha(p) for p in binaries},
                  versions={p:importlib.metadata.version(p) for p in ['numpy','scipy','msprime','asymmetree']},
                  MLMSC_II=dict(path=str(external),commit=subprocess.check_output(['git','-C',str(external),'rev-parse','HEAD'],text=True).strip(),license='GPL3 external only',source_sha256={str(p.relative_to(external)):sha(p) for p in external.rglob('*.py')}))
    dump(base/'evaluation-protocol.json',protocol)
    with tarfile.open(base/'source-snapshot.tar.gz','w:gz') as a:
        for p in files:a.add(p,arcname=str(p.relative_to(ROOT)))
    rows=[];families=[];rejections=[]
    def emit(fid,s,h,mapping,meta,etas):
        folder=base/'data'/fid;folder.mkdir(parents=True)
        (folder/'species.nwk').write_text(s+'\n');(folder/'mapping.tsv').write_text('gene\tspecies\n'+''.join(f'{g}\t{sp}\n' for g,sp in sorted(mapping.items())))
        (folder/'H.nwk').write_text(newick(h)+'\n');dump(folder/'history.json',meta);families.append(dict(family=fid,**meta))
        for ei,eta in enumerate(etas):
            drawseed=seed+len(families)*100000+ei*1000;blocks=[]
            g=forward_x1(h,eta,np.random.default_rng(drawseed),blocks) if eta is not None else copy.deepcopy(h)
            consumed=[v for b in blocks for v in [b['u'],b['v']]];assert len(consumed)==len(set(consumed))
            truth=folder/f'eta-{eta}.G.nwk';truth.write_text(newick(g)+'\n');dump(folder/f'eta-{eta}.x1.json',dict(eta=eta,blocks=blocks))
            seq=jc_sequences(g,500,np.random.default_rng(drawseed+123))
            for sites in cfg['sites']:
                short={g:s[:sites] for g,s in seq.items()};fa=folder/f'eta-{eta}.n{sites}.fasta';fa.write_text(''.join(f'>{g}\n{s}\n' for g,s in sorted(short.items())))
                for start in cfg['starts']:
                    gt=folder/f'eta-{eta}.n{sites}.{start}.nwk';gt.write_text(nj_start(short,drawseed+sites) if start=='NJ' else random_start(short,drawseed+555))
                    rows.append(dict(id=f'{fid}-eta{eta}-n{sites}-{start}',family=fid,suite=meta['suite'],condition=f'{meta["suite"]}:s{len(parse(s)[0])//2+1}:eta{eta}:n{sites}',sites=sites,start=start,directory=str(folder),alignment=str(fa),initial=str(gt),truth=str(truth),eta_true=eta,genes=len(mapping),species=len(summary(parse(s))[0]),observed_species=len(set(mapping.values()))))
    for f in range(cfg['x1_families']):
        n=8 if f%2==0 else 16;s=species_tree([f'S{i:02d}' for i in range(n)],.1,'balanced' if f%2==0 else 'ladder')
        rates=[(.03,.01,.1),(.12,.06,.2),(.05,.2,.15),(.2,.1,.3)][f%4];rng=np.random.default_rng(seed+f+50000)
        for attempt in range(10000):
            try:h,events,origin=undated_history(s,rng,rates)
            except RuntimeError:rejections.append(dict(family=f,reason='event_cap'));continue
            if h and h['children']:
                mapping,old=rename(h)
                if 6<=len(mapping)<=24 and len(set(mapping.values()))>=4:break
            rejections.append(dict(family=f,attempt=attempt,reason='copy_or_species_count'))
        else:raise RuntimeError('X selection exhausted')
        scale=.25 if f%2==0 else 1
        def shorten(node):
            if node['children']:node['length']*=scale
            for c in node['children']:shorten(c)
        shorten(h);emit(f'x1-{f:02d}',s,h,mapping,dict(suite='X1',rates=rates,origin=origin,events=events,old_labels=old,accepted_attempt=attempt,internal_scale=scale),cfg['eta'])
    for n in cfg['MSC_sizes']:
        for population in cfg['MSC_populations']:
            for shape in cfg['MSC_shapes']:
                drawseed=seed+2000000+n*1000+int(population*1000)+(0 if shape=='balanced' else 1)
                s=species_tree([f'S{i:02d}' for i in range(n)],.1,shape)
                demography=msprime.Demography.from_species_tree(s,initial_size=population,generation_time=1,time_units='yr')
                samples={node['label']:1 for node in parse(s)[0] if not node['children']}
                sequence=msprime.sim_ancestry(samples=samples,demography=demography,ploidy=1,recombination_rate=0,sequence_length=1,random_seed=drawseed)
                labels={u:sequence.population(sequence.node(u).population).metadata['name'] for u in sequence.samples()};h=nested(sequence.first().as_newick(node_labels=labels))
                def scale(node):
                    node['length']*=.1
                    for c in node['children']:scale(c)
                scale(h);mapping,old=rename(h);fid=f'msc-s{n}-N{population}-{shape}'
                emit(fid,s,h,mapping,dict(suite='MSC',population_size=population,shape=shape,seed=drawseed,old_labels=old),[None]);sequence.dump(str(base/'data'/fid/'ancestry.trees'))
    joint_start=len(rows);joint_failure=None
    for rate in cfg['joint_coalescent_rates']:
        for f in range(cfg['joint_families_per_coalescent_rate']):
            fid=f'joint-c{rate}-{f}';drawseed=seed+5000000+rate*100000+f*1000;np.random.seed(drawseed)
            st=remove_planted_root(te.species_tree_n_age(8,1,model='yule'),inplace=False)
            for i,node in enumerate(st.leaves()):node.label='ABCDEFGH'[i]
            s=export(st).strip();simulation=base/'simulation'/fid;simulation.mkdir(parents=True);sp=simulation/'species.nwk';sp.write_text(s+'\n');dtl=.05 if f==0 else .2
            for attempt in range(100):
                trial=simulation/f'attempt-{attempt}';trial.mkdir();command=[sys.executable,str(ROOT/'benchmarks/generax/mlmsc_compat.py'),str(external/'MLMSC.py'),'-i',str(sp),'-s',str(drawseed+attempt),'-c',str(rate),'-d',str(dtl),'-t',str(dtl),'-l',str(dtl),'-u','1','-r','0','-h','1'];dump(trial/'command.json',command)
                try:r=subprocess.run(command,cwd=trial,env=ENV,capture_output=True,text=True,timeout=60)
                except subprocess.TimeoutExpired:joint_failure=dict(family=fid,reason='simulator_timeout');break
                (trial/'stdout.log').write_text(r.stdout);(trial/'stderr.log').write_text(r.stderr)
                if r.returncode:joint_failure=dict(family=fid,reason='simulator_error',exit_code=r.returncode);break
                try:
                    path=list((trial/'output').glob('gene_tree_*.newick'));assert len(path)==1;h=nested(path[0].read_text().strip());mapping={};old={}
                    def relabel(node):
                        if not node['children']:gene=f'g{len(mapping):03d}';old[gene]=node['label'];mapping[gene]=node['label'];assert node['label'] in 'ABCDEFGH';node['label']=gene
                        node['length']*=.15
                        for c in node['children']:relabel(c)
                    relabel(h);assert 6<=len(summary(parse(newick(h)))[0])<=24 and len(set(mapping.values()))>=4
                except (AssertionError,ValueError,IndexError):rejections.append(dict(family=fid,attempt=attempt,reason='copy_or_species_count'));continue
                break
            else:joint_failure=dict(family=fid,reason='selection_exhausted')
            if joint_failure:break
            emit(fid,s,h,mapping,dict(suite='MLMSC-II',coalescent_rate=rate,timed_DTL_rate=dtl,old_labels=old,seed=drawseed,attempt=attempt),[None])
        if joint_failure:break
    if joint_failure:rows=rows[:joint_start];families=[f for f in families if f['suite']!='MLMSC-II']
    dump(base/'datasets.json',rows);dump(base/'generation.json',dict(families=families,rejections=rejections,joint_failure=joint_failure))
    dump(base/'input-sha256.json',{str(p.relative_to(base)):sha(p) for p in base.rglob('*') if p.is_file() and p.name!='input-sha256.json'})
    frozen(base);print(json.dumps(dict(families=len(families),inputs=len(rows),runs=2*len(rows),joint_failure=joint_failure)))

def run(base):
    protocol=frozen(base);cfg=protocol['design'];rows=[]
    for i,d in enumerate(json.loads((base/'datasets.json').read_text())):
        methods=['DTLX','DTLX_localMSC'];methods=methods[i%2:]+methods[:i%2]
        for method in methods:
            folder=base/'runs'/d['id']/method
            if (folder/'result.json').exists():rows.append(json.loads((folder/'result.json').read_text()));continue
            assert not folder.exists(),'inspect interrupted execution';folder.mkdir(parents=True)
            executable=BASELINE if method=='DTLX' else CURRENT
            command=[str(executable),'infer','--species-tree',str(Path(d['directory'])/'species.nwk'),'--gene-tree',d['initial'],'--alignment',d['alignment'],'--mapping',str(Path(d['directory'])/'mapping.tsv'),'--datatype','dna','--model','JC','--parameter-mode','ml','--reconciliation','DTLX','--x-rate','auto','--dtl-mode','undated','--species-units','topology','--origin','uniform','--ascertainment','at-least-one','--root-search','all','--root-support','off','--topology-moves','spr','--spr-radius','5','--candidate-refinements','24','--max-evaluations',str(cfg['evaluation_cap']),'--max-rounds',str(cfg['round_cap']),'--threads','1','--seed','0','--prefix',str(folder/'aioi')]
            if method!='DTLX':command+=['--local-msc','select','--local-msc-mean',str(cfg['local_prior_mean']),'--local-msc-windows',str(cfg['local_windows'])]
            dump(folder/'command.json',command);started=time.perf_counter();expired=False
            with (folder/'stdout.log').open('w') as out,(folder/'stderr.log').open('w') as err:
                process=subprocess.Popen(['/usr/bin/time','-l',*command],stdout=out,stderr=err,env=ENV,start_new_session=True)
                try:code=process.wait(timeout=cfg['time_cap'])
                except subprocess.TimeoutExpired:expired=True;os.killpg(process.pid,signal.SIGKILL);code=process.wait()
            elapsed=time.perf_counter()-started
            row=dict(dataset=d['id'],family=d['family'],suite=d['suite'],sites=d['sites'],start=d['start'],genes=d['genes'],species=d['species'],method=method,status='timeout' if expired else 'success' if code==0 else 'partial' if code==6 else 'failed',exit_code=code,wall_seconds=elapsed,output_directory=str(folder))
            if code in [0,6]:
                record=json.loads((folder/'aioi.run.json').read_text());tree=folder/'aioi.gene_tree.nwk'
                row.update(tree_path=str(tree),metrics=metrics(parse(Path(d['truth']).read_text()),parse(tree.read_text())),scores=record['scores'],estimated_model=record['model'],search=record['search'],peak_rss_bytes=record['runtime']['peak_rss_bytes'],native_seconds=record['runtime']['seconds'],local_msc_profile_seconds=record.get('local_msc_profile_seconds',0))
                assert record['search']['evaluations']<=cfg['evaluation_cap']
            dump(folder/'result.json',row);rows.append(row);dump(base/'results.json',rows)
            print(json.dumps({k:row[k] for k in ['dataset','method','status','wall_seconds']}),flush=True)
    frozen(base)

def analyze(base):
    cfg=frozen(base)['design'];rows=json.loads((base/'results.json').read_text());datasets={d['id']:d for d in json.loads((base/'datasets.json').read_text())}
    pairs=defaultdict(dict)
    for r in rows:pairs[r['dataset']][r['method']]=r
    rng=np.random.default_rng(2026101709);summary_out={}
    for suite in ['X1','MSC','MLMSC-II','all']:
        subset=[r for r in rows if suite=='all' or r['suite']==suite];family_delta=defaultdict(list);ratios=[];missing=[];objective=[];wins=ties=losses=0
        for key,p in pairs.items():
            if suite!='all' and datasets[key]['suite']!=suite:continue
            if len(p)!=2 or any('metrics' not in r for r in p.values()):missing.append(key);continue
            a,b=p['DTLX'],p['DTLX_localMSC'];delta=b['metrics']['unrooted_rf_normalized']-a['metrics']['unrooted_rf_normalized'];family_delta[a['family']].append(delta)
            wins+=delta< -1e-12;losses+=delta>1e-12;ties+=abs(delta)<=1e-12;ratios.append(b['wall_seconds']/a['wall_seconds']);objective.append(b['scores']['objective_value']-a['scores']['objective_value'])
        values=np.array([np.mean(v) for v in family_delta.values()]);boot=np.mean(values[rng.integers(len(values),size=(10000,len(values)))],axis=1) if len(values) else np.array([np.nan])
        methods={}
        for method in ['DTLX','DTLX_localMSC']:
            r=[v for v in subset if v['method']==method];ok=[v for v in r if 'metrics' in v];eta=[abs(v['estimated_model']['eta']-datasets[v['dataset']]['eta_true']) for v in ok if datasets[v['dataset']]['eta_true'] is not None]
            family_rf=defaultdict(list)
            for v in ok:family_rf[v['family']].append(v['metrics']['unrooted_rf_normalized'])
            methods[method]=dict(statuses=dict(Counter(v['status'] for v in r)),emitted=len(ok),mean_RF=float(np.mean([v['metrics']['unrooted_rf_normalized'] for v in ok])) if ok else None,mean_RF_equal_family=float(np.mean([np.mean(v) for v in family_rf.values()])) if ok else None,median_wall_seconds=float(np.median([v['wall_seconds'] for v in r])) if r else None,mean_wall_seconds=float(np.mean([v['wall_seconds'] for v in r])) if r else None,median_native_seconds=float(np.median([v['native_seconds'] for v in ok])) if ok else None,mean_peak_rss_bytes=float(np.mean([v['peak_rss_bytes'] for v in ok])) if ok else None,eta_MAE_X1=float(np.mean(eta)) if eta else None,positive_transfer_propensity_fraction=float(np.mean([v['estimated_model']['dtl_parameters']['transfer']>.001 for v in ok])) if ok else None)
        summary_out[suite]=dict(methods=methods,independent_paired_families=len(values),paired_family_mean_delta_RF=float(np.mean(values)) if len(values) else None,CI95_family_bootstrap=np.quantile(boot,[.025,.975]).tolist(),wins=wins,ties=ties,losses=losses,missing_pairs=missing,median_paired_wall_ratio=float(np.median(ratios)) if ratios else None,objective_improved=sum(v>1e-6 for v in objective),objective_tied=sum(abs(v)<=1e-6 for v in objective),objective_worse=sum(v< -1e-6 for v in objective))
    result=dict(statuses=dict(Counter(r['status'] for r in rows)),runs=len(rows),primary_prior_mean=cfg['local_prior_mean'],results=summary_out,limitations='One-family correlated quartets, fixed Exp prior, single representative per species, JC only; same DTLX criterion, heuristic candidate selection; no superiority/1000-leaf end-to-end guarantee.')
    dump(base/'analysis.json',result);print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['setup','run','analyze']);p.add_argument('--directory',type=Path,required=True);p.add_argument('--development',action='store_true');o=p.parse_args();base=o.directory.resolve()
    if o.phase=='setup':setup(base,o.development)
    elif o.phase=='run':run(base)
    else:analyze(base)
