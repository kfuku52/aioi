"""Prospective calibration/independent confirmation for an opt-in event decoder.

All inputs are generated before calibration. Confirmation cannot execute until
selection and engines are frozen. Every command, deadline, inventory and failure
is retained; timings are serial and include posterior inference and decoding.
"""
import argparse
from collections import Counter
import copy
import itertools
import json
import os
from pathlib import Path
import time
import numpy as np
import fair_compare as f
from dlx_six_study import command as base_command
from event_confidence_study import forward, frozen, stamp
from dtlx_generate import newick, forward_x1, jc_sequences
from event_accuracy import truth_events
from trees import nj_start

BASE=f.ROOT/'benchmarks/results/dtlx-improvement-20261026-final'
METHODS=('GeneRax_DL','GeneRax_DTL','aioi_DL','aioi_DTL','aioi_DTLX_before','aioi_DTLX_after')


def variants(design):
    if 'calibration_variants' in design:return copy.deepcopy(design['calibration_variants'])
    rows=[dict(name='aioi_DTL',engine='before',model='aioi_DTL',mode='off',penalty=0.),
          dict(name='aioi_DTLX_before',engine='before',model='aioi_DTLX',mode='off',penalty=0.)]
    for mode,penalty in itertools.product(design['calibration_grid']['mode'],design['calibration_grid']['x_penalty']):
        rows.append(dict(name=f'candidate_{mode}_p{penalty:g}',engine='after',model='aioi_DTLX',mode=mode,penalty=penalty))
    return rows


def config(base,phase):
    design=f.read(base/'design.json')
    data_base=Path(f.read(base/'data-source.json')['directory']) if (base/'data-source.json').exists() else base
    return dict(sources=[dict(directory=str(data_base/phase),select='all',namespace=phase)],
                budget_seconds=design['wall_seconds'],aioi_total_cap=design['aioi_max_evaluations'],
                aioi_max_rounds=design['aioi_max_rounds'],spr_radius=design['spr_radius'],seed=design['seed'])


def generate(base):
    from asymmetree import treeevolve as te
    from asymmetree.utils.phylogenetic_trees import remove_planted_root
    from generate import export
    design=f.read(base/'design.json');digests={}
    for phase in ('calibration','confirmation'):
        target=base/phase
        if target.exists():raise FileExistsError('Preserve generated data: '+str(target))
        target.mkdir();rows=[];rejected=[]
        for ri,regime in enumerate(design['regimes']):
            stress=regime=='DCSstress'
            count=design[phase+'_stress_families'] if stress else design[phase+'_families_per_regime']
            rates=(dict(duplication=design['stress_rates']['D'],transfer=design['stress_rates']['T'],loss=design['stress_rates']['L']) if stress else
                   dict(duplication=design['rates']['D'] if 'D' in regime else 0.,
                        transfer=design['rates']['T'] if 'T' in regime else 0.,loss=design['rates']['L'] if 'D' in regime else 0.))
            for family in range(count):
                n=design['species_sizes'][family%2];seed=design[phase+'_seed']+ri*1000000+family*10000
                np.random.seed(seed)
                species=export(remove_planted_root(te.species_tree_n_age(n,1,model='yule'),inplace=False),species=True).strip()
                rng=np.random.default_rng(seed);lo,hi=design['stress_gene_admission' if stress else 'gene_admission']
                for attempt in range(10000):
                    h,events,mapping,origin=forward(species,rates,rng)
                    if h and lo<=len(mapping)<=hi and len(set(mapping.values()))>=design['minimum_observed_species']:break
                    rejected.append(dict(regime=regime,family=family,attempt=attempt,genes=len(mapping),observed_species=len(set(mapping.values()))))
                else:raise RuntimeError('Admission exhausted')
                eta=design['stress_eta'] if stress else design['eta_positive'][(family//2)%2] if 'X' in regime else 0.
                blocks=[];g=forward_x1(h,eta,np.random.default_rng(seed+100),blocks)
                fid=f'{regime}-{family:03d}-s{n}';folder=target/'data'/fid;folder.mkdir(parents=True)
                (folder/'species.nwk').write_text(species+'\n');(folder/'latent-H.nwk').write_text(newick(h)+'\n');(folder/'G.nwk').write_text(newick(g)+'\n')
                (folder/'mapping.tsv').write_text('gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in sorted(mapping.items())))
                history=dict(events=events,origin=origin,rates=rates,seed=seed,attempt=attempt,eta=eta,blocks=blocks)
                f.dump(folder/'history.json',history)
                f.dump(folder/'event-truth.json',dict(events=truth_events(species,history,blocks),full_counts={e:len(blocks) if e=='X' else sum(x['event']==e for x in events) for e in 'DTLX'}))
                seq=jc_sequences(g,design['sites'],np.random.default_rng(seed+1000));fasta=folder/'alignment.fasta';initial=folder/'NJ.nwk'
                fasta.write_text(''.join(f'>{g}\n{s}\n' for g,s in sorted(seq.items())));initial.write_text(nj_start(seq,seed+design['sites']))
                rows.append(dict(id=fid,family=fid,suite=regime,regime=regime,eta_true=eta,sites=design['sites'],genes=len(mapping),species=n,model='JC',
                                 directory=str(folder),alignment=str(fasta),initial=str(initial),truth=str(folder/'G.nwk')))
        f.dump(target/'datasets.json',rows);f.dump(target/'rejections.json',rejected)
        f.dump(target/'input-sha256.json',{str(p.relative_to(target)):f.sha(p) for p in target.rglob('*') if p.is_file()})
        f.dump(target/'suite.json',config(base,phase))
        digests[phase]={f.sha(d['alignment']) for d in rows}
    historical=f.read(f.ROOT/'benchmarks/results/dlx-six-20261025-main/datasets.json')
    old={f.sha(d['alignment']) for d in historical}
    if digests['calibration']&digests['confirmation'] or old&(digests['calibration']|digests['confirmation']):raise ValueError('Overlapping alignments')
    frozen(base/'data-separation.json',dict(created_at=stamp(),alignment_hash_overlap=0,
        sizes={phase:len(hashes) for phase,hashes in digests.items()},old_inputs=len(old),design_sha256=f.sha(base/'design.json'),
        scope='Distinct simulation seeds/families/alignments; one alignment per family; stress conditioned only on prespecified gene counts'))
    print(json.dumps(dict(generated={k:len(v) for k,v in digests.items()},overlap=0)),flush=True)


def command(d,variant,engine,cfg,folder,design):
    args=base_command(d,variant['model'],Path(engine['path']),cfg,folder)
    if variant['penalty']:
        args+=['--x-penalty',str(variant['penalty'])]
    if variant['mode']!='off':
        grid=design['calibration_grid'];args+=['--event-inference',variant['mode'],'--event-draws',str(grid['draws']),'--event-seed',str(grid['event_seed'])]
        if variant['mode']=='marginal':args+=['--event-refit-rounds',str(grid['refit_rounds'])]
        if 'stability' in variant:args+=['--event-stability',str(variant['stability'])]
        if variant.get('decoder')=='sampled':args+=['--event-decoder','sampled','--event-candidates',str(variant['candidates']),'--event-x-beta',str(variant['x_beta'])]
    return args


def execute(base,before,after,generax,phase):
    design=f.read(base/'design.json');cfg=config(base,phase);data=f.datasets(cfg)
    engines=dict(before=f.engine(before),after=f.engine(after),GeneRax=f.engine(generax))
    engines.update({name:f.engine(Path(path)) for name,path in design.get('extra_engines',{}).items()})
    if phase=='calibration':choices=variants(design);repetitions=range(1)
    else:
        selection=f.read(base/'selection.json')
        if selection['engines']!=engines:raise ValueError('Selected engines changed before independent confirmation')
        choices=[]
        for name in design.get('confirmation_methods',METHODS):
            if name=='aioi_DTLX_after':v=copy.deepcopy(selection['selected']);v['name']=name
            elif name in design.get('confirmation_variants',{}):v=copy.deepcopy(design['confirmation_variants'][name])
            else:v=dict(name=name,model='aioi_DTLX' if name.endswith('_before') else name,
                        engine='GeneRax' if name.startswith('GeneRax') else 'before' if name.endswith('_before') else 'after',mode='off',penalty=0.)
            choices.append(v)
        repetitions=range(-design['warmups'],design['repetitions'])
    target=base/phase/'execution';target.mkdir(parents=True,exist_ok=False);machine=f.host()
    frozen(target/'protocol.json',dict(started_at=stamp(),phase=phase,design=design,design_sha256=f.sha(base/'design.json'),config=cfg,datasets=data,
           choices=choices,engines=engines,host=machine,selection_sha256=f.sha(base/'selection.json') if phase=='confirmation' else None,
           collector_sha256=f.sha(__file__),execute_sha256=f.function_hash(f.__file__,'execute'),background='pre-existing long-running aioi pid7913 preserved; no idle-host claim',
           evaluation_ceiling='1e7 primary native evaluations; auxiliary root-mixture refit evaluations reported separately; common60s whole-command wall deadline',
           timing='No build/test/analysis during serial confirmation; one worker; no historical timing reuse'))
    rows=[]
    for i,d in enumerate(data):
        for rep in repetitions:
            offset=(i+max(rep,0))%len(choices)
            for v in choices[offset:]+choices[:offset]:
                name=v['name'];folder=target/'runs'/f'{i:04d}-r{rep}-{name}';engine=engines[v['engine']]
                args=command(d,v,engine,cfg,folder,design)
                inputs=target/'inputs'/f'{i:04d}-r{rep}-{name}';inputs.mkdir(parents=True)
                if name.startswith('GeneRax'):
                    (inputs/'mapping.link').write_text(d['mapping_link']);(inputs/'families.txt').write_text(f.families_text(d,inputs/'mapping.link'))
                    args[args.index('--families')+1]=str(inputs/'families.txt')
                identity=dict(schema='event-improvement-execution-1',variant=v,command=args,inputs={k:f.sha(p) for k,p in d['paths'].items() if k!='truth'},
                              engine=engine,host=machine,repetition=rep,budget=cfg['budget_seconds'],
                              generated_configs={str(p):f.sha(p) for p in inputs.iterdir()},collector=f.function_hash(f.__file__,'execute'))
                load=os.getloadavg();start=stamp();measurement=f.execute(args,folder,time.perf_counter()+cfg['budget_seconds'])
                if measurement['status'] in ('success','partial') and not measurement['finished_before_deadline']:measurement['status']='late-output'
                row=dict(dataset=d['id'],family=d['family'],regime=d['regime'],method=name,repetition=rep,warmup=rep<0,
                         measurement=measurement,key=identity,key_sha256=f.digest(identity),inventory=f.inventory(folder),started_at=start,load_before=load,load_after=os.getloadavg())
                f.dump(inputs/'receipt.json',row)
                if rep>=0:rows.append(row)
            f.dump(target/'progress.json',dict(input=i+1,total=len(data),rows=len(rows),repetition=rep,statuses=dict(Counter(r['measurement']['status'] for r in rows))))
        print(json.dumps(dict(phase=phase,input=i+1,total=len(data),rows=len(rows),statuses=dict(Counter(r['measurement']['status'] for r in rows)))),flush=True)
    for name,path in [(name,Path(e['path'])) for name,e in engines.items()]:
        if f.engine(path)!=engines[name]:raise ValueError('Engine changed during study')
    f.datasets(cfg);f.dump(target/'results.json',rows);frozen(target/'finished.json',dict(finished_at=stamp(),rows=len(rows)))


def main():
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['generate','calibration','confirmation']);p.add_argument('--directory',type=Path,default=BASE)
    p.add_argument('--before',type=Path,default=f.ROOT/'build-dlx-20261025/aioi');p.add_argument('--aioi',type=Path,default=f.ROOT/'build-event-inference-final-20261026/aioi')
    p.add_argument('--generax',type=Path,default=f.ROOT/'.bench-deps/GeneRax-2.1.3/build-release-fixed-dlx-20261025/bin/generax');o=p.parse_args()
    if o.phase=='generate':generate(o.directory.resolve())
    else:execute(o.directory.resolve(),o.before.resolve(),o.aioi.resolve(),o.generax.resolve(),o.phase)


if __name__=='__main__':main()
