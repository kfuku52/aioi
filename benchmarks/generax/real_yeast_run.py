"""Receipt-verified seven-method real-data execution; no synthetic truth files."""
import argparse
from collections import Counter
import datetime
import os
from pathlib import Path
import random
import subprocess
import time

import fair_compare as f
from fair_compare_linux import install
from latest_six_refresh import command as reconciliation_command
from real_yeast_data import stamp
from generax_newick import safe_unquote,IDENTIFIER as NEWICK_ADAPTER

install(vars(f))
METHODS=('GeneRax_DL','GeneRax_DTL','aioi_DL','aioi_DLX','aioi_DTL','aioi_DTLX','IQTree_ML')


def dataset(base,row,profile):
    folder=base/row['directory'];drop=profile=='drop'
    paths=dict(alignment=folder/(profile+'.fasta'),initial=folder/(profile+'.initial.nwk'),
               mapping=folder/('mapping-drop.tsv' if drop else 'mapping.tsv'),species=folder/('species-drop.nwk' if drop else 'species.nwk'))
    return dict(id=row['family']+':'+profile,family=row['family'],profile=profile,regime=row['stratum'],
        model='WAG',datatype='aa',paths={k:str(p) for k,p in paths.items()},
        mapping_link=''.join(' '.join(line.split())+'\n' for line in paths['mapping'].read_text().splitlines()[1:]))


def engines(config):
    result={k:f.engine(Path(config[k])) for k in ('aioi','GeneRax')}
    # The official IQ-TREE Linux executable is static: no ldd library inventory.
    path=Path(config['IQTree']).resolve()
    assert path.read_bytes()[:5]==b'\x7fELF\x02'
    headers=subprocess.check_output(['readelf','-l',str(path)],text=True,env=f.ENV)
    assert 'INTERP' not in headers and 'DYNAMIC' not in headers
    result['IQTree']=dict(available=True,path=str(path),executable_sha256=f.sha(path),libraries={},
        loader_policy='ELF64_static_verified_no_INTERP_or_DYNAMIC',program_headers_sha256=f.digest(headers))
    return result


def config_for(design):
    d=design['shared_resources']
    return dict(budget_seconds=d['whole_command_wall_seconds'],aioi_total_cap=d['native_total_evaluation_cap'],
        aioi_max_rounds=d['native_max_rounds'],spr_radius=d['SPR_radius'],seed=d['seed'])


def iqargs(engine,alignment,prefix):
    return [engine['path'],'-s',str(alignment),'-st','AA','-m','WAG','-nt','1','-seed','0','-keep-ident','-safe','-pre',str(prefix)]


def execute(base,p,row,profile,method,rep,host):
    d=dataset(base,row,profile);phase=row['phase'];name=row['family']+'-'+profile+'-r'+str(rep)+'-'+method
    folder=base/'execution'/phase/'runs'/name;inputs=base/'execution'/phase/'inputs'/name
    if (inputs/'receipt.json').exists():raise FileExistsError('No implicit resume/reuse; inspect receipt')
    inputs.mkdir(parents=True,exist_ok=False)
    e=p['engines']['IQTree' if method=='IQTree_ML' else 'aioi' if method.startswith('aioi') else 'GeneRax']
    if method=='IQTree_ML':args=iqargs(e,d['paths']['alignment'],folder/'iqtree')+['-t',d['paths']['initial']]
    else:
        args=reconciliation_command(d,method,e,p['config'],folder)
        if method.startswith('GeneRax'):
            (inputs/'mapping.link').write_text(d['mapping_link']);(inputs/'families.txt').write_text(f.families_text(d,inputs/'mapping.link'))
            args[args.index('--families')+1]=str(inputs/'families.txt')
    key=dict(schema='real-yeast-command-1',dataset=d['id'],method=method,repetition=rep,
        command=args,inputs={k:f.sha(v) for k,v in d['paths'].items()},engine=e,host=host,budget_seconds=p['config']['budget_seconds'],
        generated_configs={str(x):f.sha(x) for x in inputs.iterdir()})
    measurement=f.execute(args,folder,time.perf_counter()+p['config']['budget_seconds'])
    if measurement['status'] in ('success','partial') and not measurement['finished_before_deadline']:measurement['status']='late-output'
    receipt=dict(family=row['family'],stratum=row['stratum'],profile=profile,method=method,repetition=rep,warmup=rep<0,
        measurement=measurement,key=key,key_sha256=f.digest(key),inventory=f.inventory(folder),finished_at=stamp())
    f.dump(inputs/'receipt.json',receipt)
    return receipt


def final_tree(receipt):
    folder=Path(receipt['measurement']['folder']);method=receipt['method']
    return folder/('iqtree.treefile' if method=='IQTree_ML' else 'aioi.gene_tree.nwk' if method.startswith('aioi') else 'generax/results/family/geneTree.newick')


def heldout(base,p,row,k,method,receipt):
    phase=row['phase'];target=base/'execution'/phase/p.get('heldout_directory','heldout')/(row['family']+'-cv'+str(k)+'-'+method)
    target.mkdir(parents=True,exist_ok=False);source=base/row['directory'];engine=p['engines']['IQTree'];steps=[]
    original=final_tree(receipt);converted=target/'input.tree.nwk'
    converted.write_text(safe_unquote(original.read_text()))
    adapter=dict(identifier=NEWICK_ADAPTER,source=str(original),source_sha256=f.sha(original),converted_sha256=f.sha(converted),
        operation='Remove redundant quotes only; parsed nodes, child order, labels and branch lengths identical')
    f.dump(target/'adapter.json',adapter)
    for stage in ('train','test'):
        folder=target/stage;alignment=source/(('cv' if stage=='train' else 'test')+str(k)+'.fasta')
        tree=converted if stage=='train' else target/'train/eval.treefile'
        args=iqargs(engine,alignment,folder/'eval')+['-te',str(tree),'-wsl']
        if stage=='test':args+=['-blfix']
        key=dict(command=args,alignment_sha256=f.sha(alignment),tree_sha256=f.sha(tree),engine=engine,
            training_only_fitting=stage=='train',fixed_on_test=stage=='test')
        measurement=f.execute(args,folder,time.perf_counter()+p['config']['budget_seconds'])
        rec=dict(stage=stage,measurement=measurement,key=key,key_sha256=f.digest(key),inventory=f.inventory(folder));steps.append(rec)
        f.dump(target/(stage+'-receipt.json'),rec)
        if measurement['status']!='success':break
    f.dump(target/'receipt.json',dict(family=row['family'],method=method,fold=k,steps=steps))


def family(base,p,task,pilot=False):
    phase='pilot' if pilot else 'confirmation';ids=p['pilot_order'] if pilot else p['family_order'];fid=ids[task-1]
    if not pilot:assert f.read(base/'execution/pilot/validated.json')['status']=='passed'
    row=next(r for r in p['datasets'] if r['family']==fid and r['phase']==phase)
    assert os.environ.get('NSLOTS')=='1'
    allowed=sorted(os.sched_getaffinity(0));assert len(allowed)<=2;os.sched_setaffinity(0,{allowed[0]})
    host=f.host();assert host==p['host']
    assert f.sha(base/'registration.json')==p['registration_sha256'] and f.sha(base/'selection.json')==p['selection_sha256']
    for name,digest in p['pipeline_sha256'].items():assert f.sha(Path(__file__).parent/name)==digest,name
    for name,digest in p['input_sha256'].items():
        if name.startswith(row['directory']+'/'):assert f.sha(base/name)==digest,name
    assert engines(p['tools'])==p['engines']
    target=base/'execution'/phase;alloc=target/'allocations'/str(task);alloc.parent.mkdir(parents=True,exist_ok=True)
    start=stamp();receipts=[]
    reps=(0,) if pilot else (-1,0,1,2)
    def emit(r):
        receipts.append(r)
        (target/'progress').mkdir(exist_ok=True)
        f.dump(target/'progress'/str(task),dict(family=fid,rows=len(receipts),statuses=dict(Counter(x['measurement']['status'] for x in receipts)),last_profile=r['profile'],last_method=r['method']))
    for rep in reps:
        order=list(METHODS);offset=(task+max(rep,0))%7;order=order[offset:]+order[:offset]
        for method in order:emit(execute(base,p,row,'full',method,rep,host))
    profiles=['cv'+str(k) for k in range(5)]+['alternative','drop']
    for i,profile in enumerate(profiles):
        offset=(task+i)%7;order=METHODS[offset:]+METHODS[:offset]
        for method in order:emit(execute(base,p,row,profile,method,0,host))
    # Validation work follows the inference timing block.
    for receipt in receipts:
        if receipt['profile'].startswith('cv') and receipt['measurement']['status']=='success':
            heldout(base,p,row,int(receipt['profile'][2:]),receipt['method'],receipt)
    assert engines(p['tools'])==p['engines']
    (target/'family-results').mkdir(exist_ok=True);f.dump(target/'family-results'/str(task),receipts)
    f.dump(alloc,dict(family=fid,task=task,started_at=start,finished_at=stamp(),queue=os.environ.get('QUEUE'),node=host['node'],
        slots=1,allocated_affinity=allowed,used_affinity=sorted(os.sched_getaffinity(0)),job=os.environ.get('JOB_ID'),statuses=dict(Counter(r['measurement']['status'] for r in receipts))))


def seal(base,toolconfig):
    if (base/'protocol.json').exists():raise FileExistsError('Preserve sealed protocol')
    r=f.read(base/'registration.json');design=r['design'];data=f.read(base/'datasets.json');tools=f.read(toolconfig)
    e=engines(tools);assert all(x['available'] for x in e.values())
    prior=f.read(Path(tools['prior_protocol']))
    assert e['aioi']==prior['engines']['aioi'] and e['GeneRax']==prior['engines']['GeneRax']
    for name,digest in prior['source_sha256'].items():assert f.sha(f.ROOT/name)==digest,name
    order=sorted(d['family'] for d in data if d['phase']=='confirmation');random.Random(2026102722).shuffle(order)
    pilot=sorted(d['family'] for d in data if d['phase']=='pilot')
    names=('real_yeast_run.py','real_yeast_data.py','real_yeast_metrics.py','real_yeast_20261027_design.json','real_yeast_family.sge','real_yeast_align.sge',
           'fair_compare.py','fair_compare_linux.py','latest_six_refresh.py','trees.py','event_accuracy.py','event_counts.py','generax_newick.py')
    p=dict(schema='real-yeast-execution-1',sealed_at=stamp(),design=design,datasets=data,config=config_for(design),tools=tools,engines=e,host=f.host(),
        registration_sha256=f.sha(base/'registration.json'),selection_sha256=f.sha(base/'selection.json'),input_sha256=f.read(base/'input-sha256.json'),
        source_sha256=prior['source_sha256'],pipeline_sha256={n:f.sha(Path(__file__).parent/n) for n in names},family_order=order,pilot_order=pilot,
        prior_binary_evidence=str(tools['prior_protocol']),version=prior['version'],commit=prior['commit'])
    f.dump(base/'protocol.json',p);print(dict(sealed=True,families=200,pilot=4,methods=7),flush=True)


def amend_evaluator(base):
    """Preserve initial pilot; inference keys and outputs remain byte-exact."""
    assert not (base/'execution/confirmation').exists()
    archive=base/'protocol-before-safe-unquote.json';assert not archive.exists()
    p=f.read(base/'protocol.json');archive.write_bytes((base/'protocol.json').read_bytes())
    old=dict(p['pipeline_sha256']);p['pipeline_sha256']={n:f.sha(Path(__file__).parent/n) for n in (*old,'generax_newick.py')}
    amendment=dict(recorded_at=stamp(),reason='IQ-TREE2.4.0 reads redundant quoted native gene names as different labels',
        old_protocol_sha256=f.sha(archive),old_pipeline_sha256=old,new_pipeline_sha256=p['pipeline_sha256'],
        changed_inference_commands=False,changed_inputs=False,changed_models_or_budgets=False,
        old_pilot_inference_reused='Only exact engine/input/command keys and verified original output inventories',
        heldout_scoring='Fresh safe-unquoted input for all7 methods; original failed evaluations retained',
        original_pilot_results_sha256=f.sha(base/'execution/pilot/results.json'))
    f.dump(base/'evaluator-amendment.json',amendment)
    p['heldout_directory']='heldout-safe-unquote-v1';p['evaluator_amendment_sha256']=f.sha(base/'evaluator-amendment.json')
    f.dump(base/'protocol.json',p);print(amendment,flush=True)


def reevaluate_pilot(base,p,task):
    assert os.environ.get('NSLOTS')=='1'
    allowed=sorted(os.sched_getaffinity(0));assert len(allowed)<=2;os.sched_setaffinity(0,{allowed[0]})
    fid=p['pilot_order'][task-1];row=next(d for d in p['datasets'] if d['family']==fid)
    for r in f.read(base/'execution/pilot/results.json'):
        if r['family']!=fid or not r['profile'].startswith('cv'):continue
        assert r['measurement']['status']=='success' and f.inventory(Path(r['measurement']['folder']))==r['inventory']
        assert f.digest(r['key'])==r['key_sha256'] and r['key']['command']==f.read(Path(r['measurement']['folder'])/'command.json')
        heldout(base,p,row,int(r['profile'][2:]),r['method'],r)


def merge(base,p,phase):
    target=base/'execution'/phase;data=[r for r in p['datasets'] if r['phase']==phase]
    expected=len(data)*7*(8 if phase=='pilot' else 11)
    receipts=[r for x in sorted((target/'family-results').iterdir()) for r in f.read(x)]
    assert len(receipts)==expected,(len(receipts),expected)
    profiles=['full']+['cv'+str(k) for k in range(5)]+['alternative','drop']
    expected_keys={(d['family'],profile,m,rep) for d in data for profile in profiles for m in METHODS
                   for rep in ((0,) if phase=='pilot' or profile!='full' else (-1,0,1,2))}
    assert {(r['family'],r['profile'],r['method'],r['repetition']) for r in receipts}==expected_keys
    for r in receipts:
        assert f.digest(r['key'])==r['key_sha256']
        assert f.inventory(Path(r['measurement']['folder']))==r['inventory']
    f.dump(target/'results.json',receipts)
    f.dump(target/'completion.json',dict(status='complete',rows=len(receipts),expected=expected,
        statuses=dict(Counter(r['measurement']['status'] for r in receipts)),finished_at=stamp()))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('phase',choices=['seal','pilot','family','merge','merge-pilot','amend-evaluator','reevaluate-pilot'])
    task_id=os.environ.get('SGE_TASK_ID','')
    parser.add_argument('--directory',type=Path,required=True);parser.add_argument('--tools',type=Path);parser.add_argument('--task',type=int,default=int(task_id) if task_id.isdigit() else None)
    a=parser.parse_args();base=a.directory.resolve()
    if a.phase=='seal':seal(base,a.tools.resolve())
    elif a.phase=='amend-evaluator':amend_evaluator(base)
    elif a.phase=='reevaluate-pilot':
        if a.task is None:parser.error('Reevaluation requires an array task or --task')
        reevaluate_pilot(base,f.read(base/'protocol.json'),a.task)
    elif a.phase in ('pilot','family'):
        if a.task is None:parser.error('Inference requires an array task or --task')
        family(base,f.read(base/'protocol.json'),a.task,a.phase=='pilot')
    else:merge(base,f.read(base/'protocol.json'),'pilot' if a.phase=='merge-pilot' else 'confirmation')
