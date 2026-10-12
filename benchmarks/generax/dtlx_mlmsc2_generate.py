"""Separate prespecified biological DTL+ILS supplement, frozen native engine.
Use published upstream MLMSC-II unchanged; a TreeNode API rename only.
A whole cohort is excluded on a simulator failure, never selected for avoiding it.
"""
import argparse,hashlib,importlib.metadata,json,os,subprocess,sys
from pathlib import Path
import numpy as np
from asymmetree import treeevolve as te
from asymmetree.utils.phylogenetic_trees import remove_planted_root
from generate import export
from trees import parse,summary,nj_start
from conditions_generate import random_start
from conditions_metrics import metrics
from dtlx_generate import nested,newick,jc_sequences,dump

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--seed',type=int,default=20261061);o=p.parse_args()
    root=Path.cwd();base=o.output.resolve();base.mkdir(parents=True,exist_ok=True);assert not (base/'provenance.json').exists()
    external=root/'.bench-deps/MLMSC-II';script=external/'MLMSC.py';shim=root/'benchmarks/generax/mlmsc_compat.py';assert script.exists()
    primary=json.loads((root/'benchmarks/results/dtlx-heldout/provenance.json').read_text());provenance=dict(primary)
    provenance['MLMSC_II']=dict(repository='https://github.com/QiuyiLi/MLMSC-II',commit=subprocess.check_output(['git','-C',str(external),'rev-parse','HEAD'],text=True).strip(),source_sha256={str(f.relative_to(external)):hashlib.sha256(f.read_bytes()).hexdigest() for f in external.rglob('*.py')},license='GPL-3.0 external only',upstream_unchanged=True)
    provenance['supplement_generator_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest();dump(base/'provenance.json',provenance)
    design=dict(seed=o.seed,species=8,families_per_coalescent_rate=4,coalescent_rates=[1,10],time_rates=dict(duplication=.2,transfer=.2,loss=.2),sites=[100,500],starts=['NJ','random'],genes=[6,24],sequence_branch_scale=.15)
    dump(base/'evaluation-protocol.json',dict(design=design,frozen_before_generation=True,native_engine_same_as_primary=True,supplement_after_primary_no_retuning=True,wall_cap=60,trial_cap=500000,truth='MLMSC-II observed genealogy G; H=G placeholder only because there is no X1 latent channel here',selection='valid binary 6..24 copies, no inference or event based selection; abort whole cohort on any simulator code error',model_scope='joint DTL and coalescence, no splicing separate histories',rates='timed simulator rates differ from native undated propensities',old_and_known_eta_comparators=False))
    rows=[];histories=[];rejections=[];failed=None
    for rate in [1,10]:
        for f in range(4):
            fid=f'mlmsc2-c{rate}-{f:02d}';seed=o.seed+rate*100000+f*1000;np.random.seed(seed)
            species=remove_planted_root(te.species_tree_n_age(8,1,model='yule'),inplace=False)
            # Upstream emits the first character of each species name. Supply
            # one-character species names, then uniquely label all paralogs.
            for i,v in enumerate(species.leaves()):v.label='ABCDEFGH'[i]
            text=export(species).strip();folder=base/'data'/fid;folder.mkdir(parents=True);(folder/'species.nwk').write_text(text+'\n')
            simulation=base/'simulation'/fid;simulation.mkdir(parents=True);accepted=False
            for attempt in range(100):
                trial=simulation/f'attempt-{attempt}';trial.mkdir();command=[sys.executable,str(shim),str(script),'-i',str(folder/'species.nwk'),'-s',str(seed+attempt),'-c',str(rate),'-d','.2','-t','.2','-l','.2','-u','1','-r','0','-h','1']
                env=dict(os.environ,PYTHONPATH=os.pathsep.join(str(Path(x).resolve()) for x in os.environ.get('PYTHONPATH','').split(os.pathsep) if x))
                dump(trial/'command.json',command)
                try:r=subprocess.run(command,cwd=trial,env=env,capture_output=True,text=True,timeout=60)
                except subprocess.TimeoutExpired:
                    failed=dict(family=fid,attempt=attempt,status='simulator_timeout');break
                (trial/'stdout.log').write_text(r.stdout);(trial/'stderr.log').write_text(r.stderr)
                if r.returncode:failed=dict(family=fid,attempt=attempt,status='simulator_failed',exit_code=r.returncode,stderr=str(trial/'stderr.log'));break
                files=list((trial/'output').glob('gene_tree_*.newick'));assert len(files)==1
                try:
                    h=nested(files[0].read_text().strip());mapping={};old={}
                    def rename(n):
                        if not n['children']:
                            label=f'g{len(mapping):03d}';old[label]=n['label'];mapping[label]=n['label'];assert mapping[label] in 'ABCDEFGH';n['label']=label
                        n['length']*=.15
                        for c in n['children']:rename(c)
                    rename(h);count=len(summary(parse(newick(h)))[0]);assert 6<=count<=24
                except (AssertionError,ValueError,IndexError):rejections.append(dict(family=fid,attempt=attempt,reason='gene_count_or_nonbinary'));continue
                # Contemporary tips must share a root-to-tip age in a timed genealogy.
                distances=[]
                def distance(n,d):
                    if not n['children']:distances.append(d)
                    for c in n['children']:distance(c,d+c['length'])
                distance(h,0);assert max(distances)-min(distances)<1e-8
                accepted=True;break
            if failed:break
            if not accepted:failed=dict(family=fid,status='selection_exhausted');break
            meta=dict(family=fid,suite='MLMSC-II',coalescent_rate=rate,seed=seed,accepted_attempt=attempt,command=command,old_labels=old,ultrametric_spread=max(distances)-min(distances),generative_time_rates=design['time_rates'])
            histories.append(meta);dump(folder/'history.json',meta);(folder/'mapping.tsv').write_text('gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in sorted(mapping.items())))
            truth=folder/'G.nwk';truth.write_text(newick(h)+'\n');seq=jc_sequences(h,500,np.random.default_rng(seed+50000))
            for sites in [100,500]:
                short={g:s[:sites] for g,s in seq.items()};fasta=folder/f'n{sites}.fasta';fasta.write_text(''.join(f'>{g}\n{s}\n' for g,s in sorted(short.items())))
                for start in ['NJ','random']:
                    initial=folder/f'n{sites}.{start}.nwk';initial.write_text(nj_start(short,seed+sites) if start=='NJ' else random_start(short,seed+10000))
                    rows.append(dict(id=f'{fid}-n{sites}-{start}',family=fid,suite='MLMSC-II',condition=f'MLMSC-II:c{rate}:n{sites}:{start}',eta_true=None,realized_X_blocks=0,species=8,genes=count,sites=sites,start=start,model='JC',directory=str(folder),alignment=str(fasta),initial=str(initial),truth=str(truth),latent=str(truth),seed=seed,methods=['DTL','DTLX'],initial_metrics=metrics(parse(newick(h)),parse(initial.read_text()))))
        if failed:break
    if failed:rows=[]
    dump(base/'datasets.json',rows);dump(base/'protocol.json',dict(design=design,histories=histories,rejections=rejections,status='external_simulator_failed_cohort_excluded' if failed else 'generated',failure=failed,versions={p:importlib.metadata.version(p) for p in ['scikit-bio','numpy','scipy','asymmetree']}))
    dump(base/'input-sha256.json',{str(f.relative_to(base)):hashlib.sha256(f.read_bytes()).hexdigest() for f in base.rglob('*') if f.is_file() and f.name not in ['input-sha256.json','provenance.json']})
    print(json.dumps(dict(families=len(histories),inputs=len(rows),runs=len(rows)*2,failure=failed)))

if __name__=='__main__':main()
