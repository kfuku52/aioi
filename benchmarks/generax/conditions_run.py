"""Serial frozen-binary end-to-end benchmark, retaining failures and timeouts."""
import argparse,hashlib,json,os,re,signal,subprocess,time
from pathlib import Path
from trees import parse,self_test
from conditions_metrics import metrics


def run(d,method,repeat,base,aioi,generax,timeout):
    out=base/f'repetition-{repeat}'/'runs'/d['id']/method
    if (out/'result.json').exists():return json.loads((out/'result.json').read_text())
    assert not out.exists(),f'Inspect incomplete output before retrying: {out}'
    out.mkdir(parents=True);family=Path(d['directory'])
    if method.startswith('aioi'):
        model='DTLX' if method=='aioi_X' else d['regime']
        (out/'rates.json').write_text(json.dumps(dict(duplication=.1,loss=.2,transfer=0 if model=='DL' else .1))+'\n')
        command=[str(aioi),'infer','--species-tree',str(family/'species.nwk'),'--gene-tree',d['initial'],
                 '--alignment',d['alignment'],'--mapping',str(family/'mapping.tsv'),'--datatype','dna','--model',d['model'],
                 '--parameter-mode','ml','--reconciliation',model,'--dtl-parameters',str(out/'rates.json'),
                 '--dtl-mode','undated','--species-units','topology','--root-search','all','--topology-moves','spr',
                 '--spr-radius','5','--candidate-refinements','24','--max-evaluations','500000','--max-rounds','100',
                 '--threads','1','--seed','0','--prefix',str(out/'aioi')]
        if model=='DTLX':command+=['--x-rate','auto']
        if method=='aioi_no_seed':command+=['--sequence-seed','off']
        if method=='aioi_rho':command+=['--species-quality',d['quality']]
    else:
        external_model=d['model']+'m' if '+G' in d['model'] else d['model']
        if external_model.startswith('GTR'):external_model+='+FO'
        (out/'families.txt').write_text('[FAMILIES]\n- family\n'+f'starting_gene_tree = {d["initial"]}\nalignment = {d["alignment"]}\nmapping = {family/"mapping.link"}\nsubst_model = {external_model}\n')
        command=[str(generax),'--families',str(out/'families.txt'),'--species-tree',str(family/'species.nwk'),
                 '--strategy','SPR','--rec-model','Undated'+d['regime'],'--prefix',str(out/'generax'),
                 '--seed','0','--max-spr-radius','5','--dup-rate','0.1','--loss-rate','0.2','--transfer-rate','0.1']
    env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1')
    timed=['/usr/bin/time','-l']+command
    (out/'command.json').write_text(json.dumps(dict(argv=command,time_argv=timed,timeout_seconds=timeout,
        env_overrides={k:env[k] for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS']}),indent=2)+'\n')
    start=time.perf_counter();timed_out=False
    with (out/'stdout.log').open('w') as stdout,(out/'stderr.log').open('w') as stderr:
        process=subprocess.Popen(timed,stdout=stdout,stderr=stderr,env=env,start_new_session=True)
        try:code=process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out=True;os.killpg(process.pid,signal.SIGKILL);code=process.wait()
    elapsed=time.perf_counter()-start;error=(out/'stderr.log').read_text();match=re.search(r'(\d+)\s+maximum resident set size',error)
    status='timeout' if timed_out else 'success' if code==0 else 'partial' if method.startswith('aioi') and code==6 else 'failed'
    row={k:d[k] for k in ['family','regime','sites','genes','species','suite','condition','model','scale','start']}
    row.update(dataset=d['id'],method=method,repetition=repeat,exit_code=code,status=status,wall_seconds=elapsed,
               peak_rss_bytes=int(match.group(1)) if match else None,output_directory=str(out))
    path=out/'aioi.gene_tree.nwk' if method.startswith('aioi') else out/'generax/results/family/geneTree.newick'
    if status in ['success','partial'] and path.exists():
        row['metrics']=metrics(parse(Path(d['truth']).read_text()),parse(path.read_text()))
        row['tree_path']=str(path);row['tree_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
        if method.startswith('aioi'):
            record=json.loads((out/'aioi.run.json').read_text());row.update(search=record['search'],scores=record['scores'],
                parameter_diagnostics=record['parameter_diagnostics'],seed_diagnostics=record['seed_diagnostics'],estimated_model=record['model'])
    if status in ['success','partial'] and 'metrics' not in row:row['status']='output-error'
    (out/'result.json').write_text(json.dumps(row,indent=2)+'\n')
    print(json.dumps({k:row[k] for k in ['dataset','method','repetition','status','wall_seconds']}),flush=True)
    return row


def main():
    p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);p.add_argument('--aioi',type=Path,required=True)
    p.add_argument('--generax',type=Path,required=True);p.add_argument('--timeout',type=int,default=60);p.add_argument('--limit',type=int)
    o=p.parse_args();base=o.directory.resolve();self_test()
    assert all(hashlib.sha256((base/f).read_bytes()).hexdigest()==h for f,h in json.loads((base/'input-sha256.json').read_text()).items())
    provenance=json.loads((base/'provenance.json').read_text())
    assert all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in provenance['executables_and_libraries_sha256'].items())
    datasets=json.loads((base/'datasets.json').read_text());rows=[]
    for repeat in range(max(d['repetitions'] for d in datasets)):
        for index,d in enumerate(datasets[:o.limit]):
            if repeat>=d['repetitions']:continue
            methods=d['methods'];offset=(index+repeat)%len(methods);methods=methods[offset:]+methods[:offset]
            for method in methods:
                rows.append(run(d,method,repeat,base,o.aioi.resolve(),o.generax.resolve(),o.timeout))
                (base/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
    print(json.dumps(dict(runs=len(rows),status_counts={s:sum(r['status']==s for r in rows) for s in {r['status'] for r in rows}})))

if __name__=='__main__':main()
