"""Prospective six-method accuracy and serial end-to-end timing experiment.

The historical five-method collector remains unchanged in scope. All six
methods are mandatory here; history generation is inside the timed command.
No analysis/build/test is performed during this serial measurement stage.
"""
import argparse
import copy
import json
from pathlib import Path
import time
import os
import numpy as np
import fair_compare as f
from event_confidence_study import forward,child_tips,frozen,stamp
from dtlx_generate import newick,forward_x1,jc_sequences
from event_accuracy import truth_events
from event_counts import shape
from trees import nj_start

METHODS=('GeneRax_DL','GeneRax_DTL','aioi_DL','aioi_DLX','aioi_DTL','aioi_DTLX')


def generate(base,families=12,seed=2026102521):
    from asymmetree import treeevolve as te
    from asymmetree.utils.phylogenetic_trees import remove_planted_root
    from generate import export
    base=base.resolve();base.mkdir(parents=True,exist_ok=True)
    if (base/'datasets.json').exists():raise FileExistsError('Preserve existing six-method data')
    design=dict(schema='aioi-six-event-study-1',frozen_at=stamp(),seed=seed,families_per_regime=families,
                regimes=['S','DL','DTL','X','DLX','DTLX'],sizes=[8,16],gene_admission=[4,16],observed_species_min=4,
                x_eta=[.1,.5],sites=[500,2000],methods=METHODS,repetitions=6,warmups=1,
                budget_seconds=60.,aioi_total_cap=10000000,aioi_max_rounds=1000,
                rates=dict(duplication=.25,transfer=.12,loss=.35),rho=1.,sequence='JC on G; nested prefixes',
                cohort_selection='gene count and observed species only; no realized-event, inference or accuracy filtering',
                timing='serial; one worker; six cyclic positions per input; whole inference+native history+verification+output',
                limits='same resource ceilings, not equal consumed time/evaluation counts or identical probability models',
                accuracy='exact D/T/X signatures plus Lobs frontier, multiplicity retained; physical full L not relabeled',
                FPR='truth-H candidate sites independent of inferred outputs; outside-site FP separately retained',
                stopping='fixed cohort and repetitions; no optional stopping')
    frozen(base/'design.json',design);rows=[];rejected=[]
    for ri,regime in enumerate(design['regimes']):
        rates=dict(duplication=.25 if 'D' in regime else 0.,transfer=.12 if 'T' in regime else 0.,loss=.35 if 'D' in regime else 0.)
        for family in range(families):
            n=design['sizes'][family%2];family_seed=seed+ri*1000000+family*10000
            np.random.seed(family_seed)
            species=export(remove_planted_root(te.species_tree_n_age(n,1,model='yule'),inplace=False),species=True).strip()
            rng=np.random.default_rng(family_seed)
            for attempt in range(10000):
                h,events,mapping,origin=forward(species,rates,rng)
                if h and 4<=len(mapping)<=16 and len(set(mapping.values()))>=4:break
                rejected.append(dict(regime=regime,family=family,attempt=attempt,genes=len(mapping)))
            else:raise RuntimeError('Six-method admission exhausted')
            eta=[.1,.5][(family//2)%2] if 'X' in regime else 0.
            blocks=[];g=forward_x1(h,eta,np.random.default_rng(family_seed+100),blocks)
            fid=f'{regime}-{family:03d}-s{n}';folder=base/'data'/fid;folder.mkdir(parents=True)
            (folder/'species.nwk').write_text(species+'\n');(folder/'latent-H.nwk').write_text(newick(h)+'\n')
            (folder/'G.nwk').write_text(newick(g)+'\n')
            (folder/'mapping.tsv').write_text('gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in sorted(mapping.items())))
            history=dict(events=events,origin=origin,rates=rates,seed=family_seed,attempt=attempt,eta=eta,blocks=blocks)
            f.dump(folder/'history.json',history)
            f.dump(folder/'event-truth.json',dict(events=truth_events(species,history,blocks),
                                                 full_counts={e:len(blocks) if e=='X' else sum(x['event']==e for x in events) for e in 'DTLX'}))
            seq=jc_sequences(g,2000,np.random.default_rng(family_seed+1000))
            for length in design['sites']:
                short={g:s[:length] for g,s in seq.items()};fasta=folder/f'n{length}.fasta';initial=folder/f'n{length}.NJ.nwk'
                fasta.write_text(''.join(f'>{g}\n{s}\n' for g,s in sorted(short.items())));initial.write_text(nj_start(short,family_seed+length))
                rows.append(dict(id=f'{fid}-n{length}',family=fid,suite=regime,regime=regime,eta_true=eta,sites=length,genes=len(mapping),
                                 species=n,model='JC',directory=str(folder),alignment=str(fasta),initial=str(initial),truth=str(folder/'G.nwk')))
    f.dump(base/'datasets.json',rows);f.dump(base/'rejections.json',rejected)
    f.dump(base/'input-sha256.json',{str(p.relative_to(base)):f.sha(p) for p in base.rglob('*') if p.is_file()})
    suite=dict(schema='aioi-six-event-suite-1',sources=[dict(directory=str(base),select='all',namespace='six')],
               methods=METHODS,budget_seconds=60.,aioi_total_cap=10000000,aioi_max_rounds=1000,repetitions=6,warmups=1,seed=0,spr_radius=5,
               timing_epoch=base.name+'-v1',history_in_timing=True)
    f.dump(base/'six-suite.json',suite)
    print(json.dumps(dict(families=len({d['family'] for d in rows}),inputs=len(rows),timed_runs=len(rows)*36)),flush=True)


def command(d,method,binary,cfg,folder,fixed=False):
    args=f.command(d,method,binary,cfg,folder)
    if method.startswith('aioi'):
        if fixed:
            args[1]='evaluate'
            # evaluate intentionally rejects infer-only controls.
            for option in ['--root-search','--topology-moves','--spr-radius','--candidate-refinements','--max-evaluations','--max-rounds']:
                i=args.index(option);del args[i:i+2]
        args+=['--traceback-mode','viterbi_derivation']
    else:
        args.remove('--do-not-reconcile')
        args+=['--transfer-constraint','PARENTS']
        if fixed:
            args[args.index('--strategy')+1]='EVAL';args+=['--enforce-gene-tree-root']
    return args


def execute(base,aioi,generax,stage='timed'):
    cfg=f.read(base/'six-suite.json');data=f.datasets(cfg);engines=dict(aioi=f.engine(aioi),GeneRax=f.engine(generax))
    machine=f.host();target=base/stage;target.mkdir(exist_ok=True)
    if (target/'results.json').exists():raise FileExistsError('Preserve complete runs; use a new timing epoch/directory')
    if stage=='fixed':data=[d for d in data if d['sites']==2000]
    frozen(target/'protocol.json',dict(config=cfg,engines=engines,host=machine,datasets=data,stage=stage,
                                      collector_sha256=f.sha(__file__),command_builder_sha256=f.function_hash(__file__,'command'),
                                      execute_sha256=f.function_hash(f.__file__,'execute'),started_at=stamp(),
                                      background='pre-existing long-running aioi preserved; no idle-host claim'))
    rows=[]
    for i,original in enumerate(data):
        d=copy.deepcopy(original)
        if stage=='fixed':d['paths']['initial']=d['paths']['truth']
        repetitions=range(cfg['repetitions']) if stage=='timed' else range(1)
        if stage=='timed':repetitions=range(-cfg['warmups'],cfg['repetitions'])
        for rep in repetitions:
            offset=(i+max(rep,0))%6
            for method in METHODS[offset:]+METHODS[:offset]:
                folder=target/'runs'/f'{i:04d}-r{rep}-{method}'
                engine=engines[method.split('_')[0]];binary=Path(engine['path'])
                args=command(d,method,binary,cfg,folder,stage=='fixed')
                inputs=target/'inputs'/f'{i:04d}-r{rep}-{method}';inputs.mkdir(parents=True)
                if method.startswith('GeneRax'):
                    (inputs/'mapping.link').write_text(d['mapping_link']);(inputs/'families.txt').write_text(f.families_text(d,inputs/'mapping.link'))
                    args[args.index('--families')+1]=str(inputs/'families.txt')
                identity=dict(schema='six-execution-1',method=method,repetition=rep,stage=stage,command=args,
                              inputs={k:f.sha(p) for k,p in d['paths'].items() if k!='truth'},engine=engine,host=machine,
                              generated_configs={str(p):f.sha(p) for p in inputs.iterdir() if p.is_file()},
                              budget=cfg['budget_seconds'],collector=f.function_hash(f.__file__,'execute'))
                load_before=os.getloadavg();start=stamp()
                measurement=f.execute(args,folder,time.perf_counter()+cfg['budget_seconds'])
                if measurement['status'] in ('success','partial') and not measurement['finished_before_deadline']:measurement['status']='late-output'
                record=dict(dataset=d['id'],family=d['family'],regime=d['regime'],sites=d['sites'],genes=d['genes'],species=d['species'],
                            method=method,repetition=rep,warmup=rep<0,measurement=measurement,key=identity,key_sha256=f.digest(identity),
                            started_at=start,load_before=load_before,load_after=os.getloadavg(),inventory=f.inventory(folder))
                f.dump(inputs/'receipt.json',record)
                if rep>=0:rows.append(record)
            f.dump(target/'progress.json',dict(completed_inputs=i,completed_rows=len(rows),last_dataset=d['id'],repetition=rep))
        print(json.dumps(dict(stage=stage,input=i+1,total=len(data),runs=len(rows),statuses=dict(__import__('collections').Counter(x['measurement']['status'] for x in rows)))),flush=True)
    if f.engine(aioi)!=engines['aioi'] or f.engine(generax)!=engines['GeneRax']:raise ValueError('Engine/library changed during measurements')
    f.datasets(cfg)
    f.dump(target/'results.json',rows);f.dump(target/'finished.json',dict(finished_at=stamp(),rows=len(rows),success=True))


def main():
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['generate','timed','fixed']);p.add_argument('--directory',type=Path,required=True)
    p.add_argument('--families',type=int,default=12);p.add_argument('--seed',type=int,default=2026102521)
    p.add_argument('--aioi',type=Path);p.add_argument('--generax',type=Path,default=f.ROOT/'.bench-deps/GeneRax-2.1.3/build-optimized/bin/generax');o=p.parse_args()
    if o.stage=='generate':generate(o.directory,o.families,o.seed)
    else:execute(o.directory.resolve(),o.aioi.resolve(),o.generax.resolve(),o.stage)


if __name__=='__main__':main()
