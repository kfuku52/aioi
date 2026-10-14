#!/usr/bin/env python3
"""File-only five-method wrapper around saved outputs and native fixed-state replay.

Development utility, not a native runtime dependency. Does not fit or search.
GeneRax histories are optional externally saved common documents; absent histories
remain visible. Its do-not-reconcile inference output cannot supply a history.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time
import fair_compare as fair

METHODS = ('GeneRax_DL', 'GeneRax_DTL', 'aioi_DL', 'aioi_DTL', 'aioi_DTLX')

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def verified_cache(row, method, repetition):
    folder=Path(row['folder']);raw=json.loads((folder/'cache-entry.json').read_text());entry=fair.cached(folder,raw['identity'])
    if entry['key']!=row['key'] or entry['identity']['method']!=method or entry['identity']['repetition']!=repetition:
        raise ValueError('Benchmark row/cache execution identity mismatch')
    if row['status'] in ('success','partial') and (entry['measurement']['status']!=row['status'] or not entry['measurement']['finished_before_deadline']):
        raise ValueError('Benchmark row/cache status or deadline mismatch')
    return folder,entry


def export(results, dataset, repetition, directory, aioi, supplied, ceiling):
    if directory.exists():
        raise ValueError('Output directory exists; preserve previous history exports')
    rows=json.loads(results.read_text())
    selected={r['method']:r for r in rows if r['dataset']==dataset and r['repetition']==repetition}
    if len(selected)!=sum(r['dataset']==dataset and r['repetition']==repetition for r in rows):
        raise ValueError('Duplicate benchmark method row')
    if not selected:raise ValueError('Requested dataset/repetition does not exist')
    if set(selected)-set(METHODS):raise ValueError('Unknown benchmark method row')
    for row in selected.values():
        if row.get('folder') and directory.resolve().is_relative_to(Path(row['folder']).resolve()):
            raise ValueError('History output directory must not modify an immutable inference cache')
    directory.mkdir(parents=True)
    panels=[]
    for method in METHODS:
        row=selected.get(method)
        timing={'seconds':row.get('wall_seconds') if row else None,'measured_at':row.get('provenance',{}).get('timestamp') if row else None,'conditions':{'source_results_sha256':sha(results),'execution_key':row.get('key') if row else None,'historical_inference_timing':True}}
        raw_status=row['status'] if row else 'missing'
        status={'cache-error':'failed','output-error':'failed','late-output':'timeout','unavailable':'missing'}.get(raw_status,raw_status)
        if status not in {'success','partial','failed','timeout','missing'}:raise ValueError('Unknown benchmark status')
        panel={'id':method,'label':method.replace('_',' '),'document':None,'document_sha256':None,'inference_status':status,'history_status':'missing','inference_runtime':timing,'history_runtime':{'seconds':None,'measured_at':None,'conditions':{}}}
        panels.append(panel)
        if status!=raw_status:panel['annotations']={'benchmark_status':raw_status,'benchmark_error':row.get('error')}
        if raw_status in {'cache-error','output-error','late-output'}:panel['history_status']='failed' if status=='failed' else 'timeout'
        if row and (row.get('folder') or status in ('success','partial')):
            try:
                folder,entry=verified_cache(row,method,repetition)
                if method.startswith('GeneRax') and status in ('success','partial'):
                    relative='generax/results/family/geneTree.newick';tree=folder/relative
                    if Path(row['tree_path']).resolve()!=tree.resolve() or row['tree_sha256']!=entry['files'][relative]:
                        raise ValueError('GeneRax tree is not the inventoried cache output')
            except (ValueError,KeyError,OSError) as error:
                panel.update(inference_status='failed',history_status='failed',annotations={'benchmark_status':raw_status,'cache_verification_error':str(error)})
                continue
        if method in supplied:
            source=supplied[method];target=directory/(method+'.reconciliation.json');shutil.copyfile(source,target)
            panel.update(document=target.name,document_sha256=sha(target),history_status='available')
            panel['history_runtime']['conditions']={'source':'explicit saved common document','path':str(source.resolve()),'newly_reconstructed':False}
            continue
        if not row or status not in ('success','partial'):
            continue
        if method.startswith('GeneRax'):
            tree=Path(row['tree_path'])
            if sha(tree)!=row['tree_sha256']:raise ValueError('GeneRax final tree hash mismatch')
            target=directory/(method+'.gene_tree.nwk');shutil.copyfile(tree,target)
            panel.update(document=target.name,document_sha256=sha(target))
            panel['annotations']={'history_unavailable_reason':'Inference was measured with --do-not-reconcile; no replacement native model is used.'}
            continue
        folder=Path(row['folder']);prefix=directory/method;command=[str(aioi.resolve()),'reconcile','--run',str(folder/'aioi.run.json'),'--prefix',str(prefix)]
        started=time.perf_counter();date=datetime.now(timezone.utc).isoformat();code=None
        try:
            completed=subprocess.run(command,text=True,capture_output=True,timeout=ceiling)
            code=completed.returncode;stdout,stderr=completed.stdout,completed.stderr
            history_status='available' if code==0 else 'unsupported' if code==3 else 'failed'
        except subprocess.TimeoutExpired as error:
            stdout=error.stdout or b'';stderr=error.stderr or b'';history_status='timeout'
            if isinstance(stdout,bytes):stdout=stdout.decode(errors='replace')
            if isinstance(stderr,bytes):stderr=stderr.decode(errors='replace')
        (directory/(method+'.stdout.log')).write_text(stdout);(directory/(method+'.stderr.log')).write_text(stderr)
        elapsed=time.perf_counter()-started
        panel['history_status']=history_status;panel['history_runtime']={'seconds':elapsed,'measured_at':date,'conditions':{'command':command,'binary_sha256':sha(aioi),'wall_ceiling_seconds':ceiling,'refitted':False,'exit_code':code}}
        target=Path(str(prefix)+'.reconciliation.json')
        if history_status=='available':
            marker=json.loads(Path(str(prefix)+'.completed.json').read_text())
            for name,digest in marker['files'].items():
                if sha(directory/name)!=digest:raise ValueError('Restored bundle inventory mismatch')
            panel.update(document=target.name,document_sha256=sha(target))
    manifest={'schema_version':'0.1.0','kind':'reconciliation_comparison','mode':'inferred_trees','shared_context':{'upper_tree_sha256':None,'gene_tree_sha256':None,'mapping_sha256':None},'view':{'schema_version':'0.1.0','kind':'reconciliation_view','layout':'topology_embedded'},'panels':panels}
    path=directory/'comparison.json';path.write_text(json.dumps(manifest,indent=2,allow_nan=False)+'\n');return path

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--results',type=Path,required=True);p.add_argument('--dataset',required=True);p.add_argument('--repetition',type=int,default=0);p.add_argument('--directory',type=Path,required=True);p.add_argument('--aioi',type=Path,required=True);p.add_argument('--history-document',action='append',default=[],metavar='METHOD=JSON');p.add_argument('--history-wall-ceiling',type=float,default=60)
    a=p.parse_args();supplied={}
    for item in a.history_document:
        method,path=item.split('=',1)
        if method not in METHODS or method in supplied:p.error('Unknown/duplicate history-document method')
        supplied[method]=Path(path)
    if not 0<a.history_wall_ceiling<86400:p.error('Invalid history ceiling')
    print(export(a.results,a.dataset,a.repetition,a.directory,a.aioi,supplied,a.history_wall_ceiling))
if __name__=='__main__':main()
