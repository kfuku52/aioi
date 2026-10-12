"""Sequential one-family subprocess comparison; never links benchmark code.

GeneRax 2.1.3 help is archived. Its help misspells --strategy as
--geneSearchStrategy; both are present in the pinned argument parser.
--dtl-rates-opt NONE is checked against that parser and each run's rate log.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import time
from trees import parse, metrics, self_test

METHODS = ['aioi_DL','aioi_DTL','aioi_DTLX_eta01','GeneRax_DL_fixed','GeneRax_DTL_fixed',
           'GeneRax_DL_ml','GeneRax_DTL_ml','aioi_DL_ml','aioi_DTL_ml','aioi_DTLX_ml']


def run(dataset, method, directory, aioi, generax, ml_protocol=False):
    out = directory/'runs'/dataset['id']/method
    if (out/'result.json').exists():
        return json.loads((out/'result.json').read_text())
    if out.exists(): raise RuntimeError(f'Incomplete output exists: {out}; inspect before rerunning')
    out.mkdir(parents=True)
    family = Path(dataset['directory']); model = 'DL' if '_DL_' in method or method.endswith('_DL') else 'DTL'
    if method.startswith('aioi'):
        model = 'DTLX' if 'DTLX' in method else model
        rates = {'duplication':.1,'transfer':0.0 if model=='DL' else .1,'loss':.2}
        (out/'rates.json').write_text(json.dumps(rates)+'\n')
        command = [str(aioi),'infer','--species-tree',str(family/'species.nwk'),
            '--gene-tree',dataset['initial'],'--alignment',dataset['alignment'],
            '--mapping',str(family/'mapping.tsv'),'--datatype','dna','--model','JC',
            '--parameter-mode','ml' if method.endswith('_ml') else 'fixed','--reconciliation',model,'--dtl-parameters',str(out/'rates.json'),
            '--dtl-mode','undated','--species-units','topology','--root-search','all',
            '--topology-moves','spr','--spr-radius','5' if ml_protocol else '0','--candidate-refinements','24' if ml_protocol else '8',
            '--max-evaluations','500000' if ml_protocol else '100000','--max-rounds','100','--threads','1','--seed','0',
            '--prefix',str(out/'aioi')]
        if model=='DTLX': command += ['--x-rate','auto' if method.endswith('_ml') else 'fixed:0.1']
    else:
        (out/'families.txt').write_text('[FAMILIES]\n- family\n'+
            f'starting_gene_tree = {dataset["initial"]}\nalignment = {dataset["alignment"]}\n'+
            f'mapping = {family/"mapping.link"}\nsubst_model = JC\n')
        command = [str(generax),'--families',str(out/'families.txt'),'--species-tree',str(family/'species.nwk'),
            '--strategy','SPR','--rec-model','Undated'+model,'--prefix',str(out/'generax'),
            '--seed','0' if ml_protocol else str(dataset['seed']),'--max-spr-radius','5']
        if method.endswith('_fixed'):
            command += ['--dtl-rates-opt','NONE','--dup-rate','0.1','--loss-rate','0.2','--transfer-rate','0.1']
        elif ml_protocol:
            command += ['--dup-rate','0.1','--loss-rate','0.2','--transfer-rate','0.1']
    # This comparison was measured on macOS. Do not pretend another OS has been run.
    assert platform.system()=='Darwin'
    timed = ['/usr/bin/time','-l']+command
    env = dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1')
    (out/'command.json').write_text(json.dumps({'argv':command,'time_argv':timed,
        'env_overrides':{k:env[k] for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS']}},indent=2)+'\n')
    start = time.perf_counter()
    with (out/'stdout.log').open('w') as stdout,(out/'stderr.log').open('w') as stderr:
        process = subprocess.run(timed,stdout=stdout,stderr=stderr,env=env,timeout=600)
    elapsed = time.perf_counter()-start
    error = (out/'stderr.log').read_text(); match = re.search(r'(\d+)\s+maximum resident set size',error)
    row = {'dataset':dataset['id'],'family':dataset['family'],'regime':dataset['regime'],
        'sites':dataset['sites'],'genes':dataset['genes'],'method':method,'exit_code':process.returncode,
        'wall_seconds':elapsed,'peak_rss_bytes':int(match.group(1)) if match else None,
        'status':'success' if process.returncode==0 else 'partial' if method.startswith('aioi') and process.returncode==6 else 'failed'}
    if row['status']!='failed':
        if method.startswith('aioi'):
            record = json.loads((out/'aioi.run.json').read_text()); path = out/'aioi.gene_tree.nwk'
            row['search'] = record['search']; row['scores'] = record['scores']
        else:
            path = out/'generax'/'results'/'family'/'geneTree.newick'
        truth = parse((family/'truth.nwk').read_text()); estimate = parse(path.read_text())
        row['metrics'] = metrics(truth,estimate)
        row['tree_path'] = str(path); row['tree_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
    (out/'result.json').write_text(json.dumps(row,indent=2)+'\n')
    print(json.dumps({k:row[k] for k in ['dataset','method','status','wall_seconds']}),flush=True)
    return row


def main():
    p = argparse.ArgumentParser(); p.add_argument('--directory',type=Path,required=True)
    p.add_argument('--aioi',type=Path,required=True); p.add_argument('--generax',type=Path,required=True)
    p.add_argument('--limit',type=int); p.add_argument('--methods',nargs='+',choices=METHODS,default=METHODS)
    p.add_argument('--ml-protocol',action='store_true');p.add_argument('--repetitions',type=int,default=1)
    p.add_argument('--matched-only',action='store_true')
    o = p.parse_args(); self_test(); directory = o.directory.resolve()
    hashes = json.loads((directory/'input-sha256.json').read_text())
    assert all(hashlib.sha256((directory/f).read_bytes()).hexdigest()==h for f,h in hashes.items()),'Input mutation'
    datasets = json.loads((directory/'datasets.json').read_text()); rows = []
    for repetition in range(o.repetitions):
        for index,d in enumerate(datasets[:o.limit]):
            selected=[m for m in o.methods if m in [f'aioi_{d["regime"]}_ml','aioi_DTLX_ml',f'GeneRax_{d["regime"]}_ml']] if o.matched_only else o.methods
            offset=(index+repetition)%len(selected)
            ordered=selected[offset:]+selected[:offset] if o.ml_protocol else selected
            for method in ordered:
                destination=directory/f'repetition-{repetition}' if o.ml_protocol else directory
                row = run(d,method,destination,o.aioi.resolve(),o.generax.resolve(),o.ml_protocol)
                row['repetition']=repetition;rows.append(row)
                if row['status']=='failed': raise RuntimeError(f'Failed run: {d["id"]} {method}')
            (directory/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
    print(json.dumps({'completed':len(rows),'partial':sum(r['status']=='partial' for r in rows)}),flush=True)

if __name__=='__main__': main()
