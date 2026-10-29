"""Prespecified six-method confirmation, with no accuracy-dependent decisions."""
import argparse
from collections import Counter,defaultdict
import copy
import datetime
from pathlib import Path
import subprocess
import time
import os
import platform

import numpy as np
import fair_compare as f
from latest_six_refresh import METHODS, command

if platform.system()=='Linux':
    from fair_compare_linux import install
    install(vars(f))


def stamp():return datetime.datetime.now(datetime.timezone.utc).isoformat()


def config(design,directory,namespace):
    d=design['inference']
    source=dict(directory=str(directory),select='all',namespace=namespace)
    if (directory/'datasets-execution.json').exists():source['manifest']='datasets-execution.json'
    return dict(sources=[source],budget_seconds=d['whole_command_wall_seconds'],
        aioi_total_cap=d['native_total_evaluation_cap'],aioi_max_rounds=d['native_max_rounds'],spr_radius=d['spr_radius'],seed=d['seed'])


def engines(aioi,generax):
    result=dict(aioi=f.engine(aioi),GeneRax=f.engine(generax))
    if not all(v['available'] for v in result.values()):raise ValueError('Required engine unavailable')
    return result


def prepare(base):
    from dtlx_generate import jc_sequences,newick
    from trees import nj_start
    from rf_power_generate import rf
    import dendropy
    from dendropy.calculate import treecompare
    design=f.read(base/'design.json');selection=f.read(base/'selection.json')
    if selection['design_sha256']!=f.sha(base/'design.json') or selection['method_accuracy_used']:raise ValueError('Registered design or NJ-only selection changed')
    families=f.read(base/'pilot/families.json');sources={r['id']:f.read(r['source']) for r in families}
    replay=[];selected={}
    for row in f.read(base/'pilot/nj-results.json'):
        item=sources[row['family']];g=copy.deepcopy(item['g'])
        def scale(n):
            n['length']*=row['scale']
            for c in n['children']:scale(c)
        scale(g);seq=jc_sequences(g,max(design['pilot_grid']['sites']),np.random.default_rng(item['seed']+701));short={k:v[:row['sites']] for k,v in seq.items()}
        initial=nj_start(short,item['seed']+row['sites']);truth=newick(g)
        if rf(truth,initial)!=dict(raw=row['raw'],normalized=row['normalized']):raise ValueError('Pilot NJ replay differs')
        taxa=dendropy.TaxonNamespace();opts=dict(schema='newick',taxon_namespace=taxa,rooting='force-unrooted',preserve_underscores=True)
        trees=[dendropy.Tree.get(data=x,**opts) for x in (truth,initial)]
        if treecompare.symmetric_difference(*trees)!=row['raw']:raise ValueError('Independent pilot RF differs')
        replay.append(dict(**row,gene_tree=truth,NJ=initial,independent_RF=row['raw']))
        if row['sites']==selection['selected']['moderate']['sites'] and row['scale']==selection['selected']['moderate']['scale']:
            selected[row['family']]=(g,short,initial)
    f.dump(base/'pilot/independent-nj-replay.json',dict(status='passed',checks=len(replay),rows=replay,method_accuracy_used=False))
    target=base/'feasibility-inputs';target.mkdir(exist_ok=False);rows=[]
    for mechanism in design['generators']:
        item=max((x for x in sources.values() if x['generator']==mechanism),key=lambda x:(x['genes'],x['id']))
        g,seq,initial=selected[item['id']];folder=target/'data'/item['id'];folder.mkdir(parents=True)
        (folder/'species.nwk').write_text(item['species_text']+'\n');(folder/'G.nwk').write_text(newick(g)+'\n')
        (folder/'alignment.fasta').write_text(''.join(f'>{k}\n{v}\n' for k,v in sorted(seq.items())))
        (folder/'NJ.nwk').write_text(initial);(folder/'mapping.tsv').write_text('gene\tspecies\n'+''.join(f'{k}\t{v}\n' for k,v in sorted(item['mapping'].items())))
        rows.append(dict(id=item['id'],family=item['id'],generator=mechanism,regime=item['regime'],suite='feasibility',genes=item['genes'],model='JC',
            sites=len(next(iter(seq.values()))),directory=str(folder),initial=str(folder/'NJ.nwk'),alignment=str(folder/'alignment.fasta'),truth=str(folder/'G.nwk')))
    f.dump(target/'datasets.json',rows);f.dump(target/'input-sha256.json',{str(p.relative_to(target)):f.sha(p) for p in target.rglob('*') if p.is_file()})
    print(dict(pilot_independent_RF_checks=len(replay),feasibility_families=2),flush=True)


def measured(d,method,engine,cfg,target,index,rep,host):
    folder=target/'runs'/f'{index:04d}-r{rep}-{method}';args=command(d,method,engine,cfg,folder)
    inputs=target/'inputs'/f'{index:04d}-r{rep}-{method}';inputs.mkdir(parents=True)
    if method.startswith('GeneRax'):
        (inputs/'mapping.link').write_text(d['mapping_link']);(inputs/'families.txt').write_text(f.families_text(d,inputs/'mapping.link'))
        args[args.index('--families')+1]=str(inputs/'families.txt')
    key=dict(schema='event-improvement-execution-1',variant=dict(name=method,model=method,engine='aioi' if method.startswith('aioi') else 'GeneRax',mode='off',penalty=0.),
        command=args,inputs={k:f.sha(p) for k,p in d['paths'].items() if k!='truth'},engine=engine,host=host,repetition=rep,budget=cfg['budget_seconds'],
        generated_configs={str(p):f.sha(p) for p in inputs.iterdir()},collector=host['collector'])
    start=stamp();load=os.getloadavg();measurement=f.execute(args,folder,time.perf_counter()+cfg['budget_seconds'])
    if measurement['status'] in ('success','partial') and not measurement['finished_before_deadline']:measurement['status']='late-output'
    row=dict(dataset=d['id'],family=d['family'],regime=d['regime'],method=method,repetition=rep,warmup=rep<0,
        measurement=measurement,key=key,key_sha256=f.digest(key),inventory=f.inventory(folder),started_at=start,load_before=load,load_after=os.getloadavg(),reused=False)
    f.dump(inputs/'receipt.json',row);return row


def feasibility(base,aioi,generax):
    design=f.read(base/'design.json');cfg=config(design,base/'feasibility-inputs','feasibility');data=f.datasets(cfg);e=engines(aioi,generax);target=base/'feasibility'
    target.mkdir(exist_ok=False);host=f.host();rows=[]
    f.dump(target/'protocol.json',dict(started_at=stamp(),engines=e,config=cfg,datasets=data,accuracy_not_read=True))
    for index,d in enumerate(data):
        for method in METHODS:
            row=measured(d,method,e['aioi' if method.startswith('aioi') else 'GeneRax'],cfg,target,index,0,host);rows.append(row)
            print(dict(phase='feasibility',dataset=d['id'],method=method,status=row['measurement']['status']),flush=True)
    f.dump(target/'results.json',rows)
    if any(r['measurement']['status']!='success' for r in rows):raise RuntimeError('Prespecified common feasibility budget failed; do not start confirmation')
    for method,engine in e.items():
        if f.engine(Path(engine['path']))!=engine:raise ValueError('Feasibility engine changed')
    f.dump(target/'passed.json',dict(status='passed',commands=len(rows),accuracy_used=False,finished_at=stamp()))


def seal(base,aioi,generax):
    design=f.read(base/'design.json');cfg=config(design,base/'confirmation','confirmation');data=f.datasets(cfg);e=engines(aioi,generax)
    if len(data)!=240 or len({d['family'] for d in data})!=120:raise ValueError('Prespecified confirmation matrix differs')
    if f.read(base/'feasibility/passed.json')['status']!='passed':raise ValueError('Feasibility not passed')
    released=f.read(base/'release/receipt.json')
    if e['aioi']['executable_sha256']!=released['binary_sha256'] or released['status']!='pass':raise ValueError('Actual delivered binary differs')
    for p,h in released['source'].items():
        if f.sha(f.ROOT/p)!=h:raise ValueError('Delivered native source changed: '+p)
    # Each independent genealogy contributes two nested alignment prefixes.
    family_ids=sorted({d['family'] for d in data});order=list(np.random.default_rng(design['seeds']['execution_order']).permutation(family_ids))
    pipeline={p:f.sha(Path(__file__).parent/p) for p in ('rf_power_run.py','rf_power_generate.py','latest_six_refresh.py','fair_compare.py','fair_compare_linux.py','event_improvement_analysis.py','event_improvement_study.py','dlx_six_study.py','event_accuracy.py','event_counts.py','trees.py','rf_power_family.sge')}
    choices=[dict(name=m,model=m,engine='aioi' if m.startswith('aioi') else 'GeneRax',mode='off',penalty=0.) for m in METHODS]
    protocol=dict(schema='aioi-rf-power-execution-1',phase='confirmation',registered_at=stamp(),version=design['software_version'],commit=design['source_commit'],
        design=dict(repetitions=3,warmups=1,source='registered_design'),registered_design=design,design_sha256=f.sha(base/'design.json'),
        selection_sha256=f.sha(base/'selection.json'),config=cfg,datasets=data,choices=choices,engines=e,host=f.host(),source_sha256=released['source'],
        pipeline_sha256=pipeline,family_order=[str(x) for x in order],all_method_results_fresh=True,
        initial_NJ_only_selection=f.read(base/'selection.json')['selected'],background='Grid Engine array; each family executes all six methods sequentially on one allocated CPU; concurrent families',
        execution_amendment=f.read(base/'execution-amendment.json'),input_manifest_sha256=f.sha(base/'confirmation/input-sha256.json'))
    if (base/'protocol.json').exists():raise FileExistsError('Preserve sealed epoch')
    f.dump(base/'protocol.json',protocol)
    target=base/'confirmation/execution';target.mkdir(parents=True,exist_ok=False);f.dump(target/'protocol.json',protocol)
    print(dict(sealed=True,independent_families=120,inputs=240,methods=6,measured=4320,warmups=1440),flush=True)


def unchanged(base,p,family=None):
    if f.sha(base/'design.json')!=p['design_sha256'] or f.sha(base/'selection.json')!=p['selection_sha256']:raise ValueError('Design or difficulty selection changed')
    for name,h in p['pipeline_sha256'].items():
        if f.sha(Path(__file__).parent/name)!=h:raise ValueError('Measured pipeline changed: '+name)
    for name,h in p['source_sha256'].items():
        if f.sha(f.ROOT/name)!=h:raise ValueError('Native source changed: '+name)
    for e in p['engines'].values():
        if f.engine(Path(e['path']))!=e:raise ValueError('Engine/library changed')
    if f.sha(base/'confirmation/input-sha256.json')!=p['input_manifest_sha256']:raise ValueError('Input manifest changed')
    manifest=f.read(base/'confirmation/input-sha256.json')
    if family is None:
        if f.datasets(p['config'])!=p['datasets']:raise ValueError('Dataset matrix changed')
        paths=manifest
    else:
        paths={name:h for name,h in manifest.items() if any(name.startswith(str(Path(d['directory']).relative_to(base/'confirmation'))+'/') for d in p['datasets'] if d['family']==family)}
    for name,h in paths.items():
        if f.sha(base/'confirmation'/name)!=h:raise ValueError('Frozen input/truth changed: '+name)


def portable_inputs(base):
    """Path metadata derivation only; every scientific input remains byte-exact."""
    for folder in (base/'feasibility-inputs',base/'confirmation'):
        old=f.read(folder/'datasets.json');rows=[];manifest=f.read(folder/'input-sha256.json')
        for d in old:
            d=dict(d)
            for field in ('directory','alignment','initial','truth'):
                marker='/'+folder.name+'/'
                tail=d[field].split(marker,1)[1];d[field]=str(folder/tail)
            rows.append(d)
        f.dump(folder/'datasets-execution.json',rows);manifest['datasets-execution.json']=f.sha(folder/'datasets-execution.json');f.dump(folder/'input-sha256.json',manifest)
    print(dict(path_metadata_relocated=True,scientific_input_bytes_changed=False),flush=True)


def run_family(base,task):
    p=f.read(base/'protocol.json');index=task-1
    if not 0<=index<120:raise ValueError('Array task must be1..120')
    if os.environ.get('NSLOTS')!='1':raise ValueError('A family requires exactly one allocated slot')
    allowed=sorted(os.sched_getaffinity(0))
    if len(allowed) not in (1,2):raise ValueError('Expected Grid Engine binding to one physical core')
    os.sched_setaffinity(0,{allowed[0]})
    fid=p['family_order'][index];unchanged(base,p,fid);host=f.host()
    if host!=p['host']:raise ValueError('Family node/CPU/environment differs from the sealed measurement host')
    target=base/'confirmation/execution';allocation=dict(task=task,family=fid,job_id=os.environ.get('JOB_ID'),queue=os.environ.get('QUEUE'),node=platform.node(),
        slots=int(os.environ['NSLOTS']),allocated_affinity=allowed,used_affinity=sorted(os.sched_getaffinity(0)),binding=os.environ.get('SGE_BINDING'),started_at=stamp())
    alloc=target/'allocations'/f'{task:04d}.json';alloc.parent.mkdir(exist_ok=True);f.dump(alloc,allocation)
    data={d['profile']:(i,d) for i,d in enumerate(p['datasets']) if d['family']==fid};rows=[]
    for rep in range(-1,3):
        levels=('challenging','moderate') if (index+max(rep,0))%2==0 else ('moderate','challenging')
        for profile in levels:
            dataset_index,d=data[profile];level_index=0 if profile=='challenging' else 1;offset=(index+level_index*3+max(rep,0))%6
            for method in METHODS[offset:]+METHODS[:offset]:
                row=measured(d,method,p['engines']['aioi' if method.startswith('aioi') else 'GeneRax'],p['config'],target,dataset_index,rep,host)
                if rep>=0:rows.append(row)
        progress=target/'family-progress'/f'{task:04d}.json';progress.parent.mkdir(exist_ok=True)
        f.dump(progress,dict(task=task,family=fid,repetition=rep,rows=len(rows),statuses=dict(Counter(r['measurement']['status'] for r in rows))))
    unchanged(base,p,fid);out=target/'family-results'/f'{task:04d}.json';out.parent.mkdir(exist_ok=True);f.dump(out,rows)
    allocation.update(finished_at=stamp(),measured_rows=len(rows),statuses=dict(Counter(r['measurement']['status'] for r in rows)));f.dump(alloc,allocation)
    print(allocation,flush=True)


def merge(base):
    p=f.read(base/'protocol.json');unchanged(base,p);target=base/'confirmation/execution';rows=[];warmups=[]
    for path in sorted((target/'inputs').glob('*/receipt.json')):
        r=f.read(path)
        (warmups if r['warmup'] else rows).append(r)
    actual={(r['dataset'],r['method'],r['repetition']):r for r in rows}
    if len(actual)!=len(rows):raise ValueError('Duplicate executed slots')
    matrix=[]
    for d in p['datasets']:
        for m in METHODS:
            for rep in range(3):
                r=actual.get((d['id'],m,rep));matrix.append(dict(dataset=d['id'],family=d['family'],profile=d['profile'],method=m,repetition=rep,
                    status=r['measurement']['status'] if r else 'missing'))
    f.dump(target/'results.json',rows);f.dump(target/'completion-matrix.json',matrix)
    f.dump(target/'finished.json',dict(finished_at=stamp(),planned=len(matrix),actual=len(rows),statuses=dict(Counter(r['status'] for r in matrix)),warmup_statuses=dict(Counter(r['measurement']['status'] for r in warmups))))


def run(base):
    p=f.read(base/'protocol.json');unchanged(base,p);target=base/'confirmation/execution';target.mkdir(parents=True,exist_ok=False);f.dump(target/'protocol.json',p)
    data={d['id']:d for d in p['datasets']};by_family=defaultdict(dict)
    for index,d in enumerate(p['datasets']):by_family[d['family']][d['profile']]=(index,d)
    rows=[]
    for family_index,fid in enumerate(p['family_order']):
        for rep in range(-1,3):
            levels=('challenging','moderate') if (family_index+max(rep,0))%2==0 else ('moderate','challenging')
            for profile in levels:
                index,d=by_family[fid][profile];level_index=0 if profile=='challenging' else 1;offset=(family_index+level_index*3+max(rep,0))%6
                for method in METHODS[offset:]+METHODS[:offset]:
                    e=p['engines']['aioi' if method.startswith('aioi') else 'GeneRax'];row=measured(d,method,e,p['config'],target,index,rep,p['host'])
                    if rep>=0:rows.append(row)
        f.dump(target/'progress.json',dict(families=family_index+1,total=120,measured_rows=len(rows),statuses=dict(Counter(r['measurement']['status'] for r in rows))))
        print(dict(phase='confirmation',families=family_index+1,total=120,rows=len(rows),statuses=dict(Counter(r['measurement']['status'] for r in rows))),flush=True)
    unchanged(base,p);f.dump(target/'results.json',rows);f.dump(target/'finished.json',dict(finished_at=stamp(),measured_rows=len(rows)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('phase',choices=('prepare','feasibility','seal','run','portable','family','merge'));p.add_argument('--directory',type=Path,required=True)
    p.add_argument('--aioi',type=Path);p.add_argument('--generax',type=Path);args=p.parse_args();base=args.directory.resolve()
    if args.phase=='prepare':prepare(base)
    elif args.phase=='run':run(base)
    elif args.phase=='portable':portable_inputs(base)
    elif args.phase=='family':run_family(base,int(os.environ['SGE_TASK_ID']))
    elif args.phase=='merge':merge(base)
    else:globals()[args.phase](base,args.aioi.resolve(),args.generax.resolve())
