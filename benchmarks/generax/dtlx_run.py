"""Serial DTL vs DTLX with identical free D/T/L, inputs, starts and caps."""
import argparse, hashlib, json, os, re, signal, subprocess, time
from pathlib import Path
from trees import parse
from conditions_metrics import metrics
from dtlx_generate import dump


def run(d,method,base,exe,timeout,cap):
    out=base/'runs'/d['id']/method
    if (out/'result.json').exists():return json.loads((out/'result.json').read_text())
    assert not out.exists(),f'Inspect incomplete run: {out}'
    out.mkdir(parents=True);family=Path(d['directory']);reconciliation='DTL' if method=='DTL' else 'DTLX'
    command=[str(exe),'infer','--species-tree',str(family/'species.nwk'),'--gene-tree',d['initial'],'--alignment',d['alignment'],'--mapping',str(family/'mapping.tsv'),'--datatype','dna','--model','JC','--parameter-mode','ml','--reconciliation',reconciliation,'--dtl-mode','undated','--species-units','topology','--origin','uniform','--ascertainment','at-least-one','--root-search','all','--topology-moves','spr','--spr-radius','5','--candidate-refinements','24','--max-evaluations',str(cap),'--max-rounds','100','--threads','1','--seed','0','--prefix',str(out/'aioi')]
    if reconciliation=='DTLX':command+=['--x-rate',f'fixed:{d["eta_true"]}' if method=='DTLX_known_eta' else 'auto']
    env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1')
    dump(out/'command.json',dict(argv=command,timeout_seconds=timeout,evaluation_cap=cap,env_overrides={k:env[k] for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS']},extra_information=method=='DTLX_known_eta'))
    start=time.perf_counter();timed_out=False
    with (out/'stdout.log').open('w') as stdout,(out/'stderr.log').open('w') as stderr:
        process=subprocess.Popen(['/usr/bin/time','-l']+command,stdout=stdout,stderr=stderr,env=env,start_new_session=True)
        try:code=process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:timed_out=True;os.killpg(process.pid,signal.SIGKILL);code=process.wait()
    elapsed=time.perf_counter()-start;match=re.search(r'(\d+)\s+maximum resident set size',(out/'stderr.log').read_text())
    row={k:d[k] for k in ['family','suite','condition','eta_true','realized_X_blocks','species','genes','sites','start']}
    row.update(dataset=d['id'],method=method,status='timeout' if timed_out else 'success' if code==0 else 'partial' if code==6 else 'failed',exit_code=code,wall_seconds=elapsed,peak_rss_bytes=int(match.group(1)) if match else None,output_directory=str(out),binary_sha256=hashlib.sha256(exe.read_bytes()).hexdigest())
    if code in [0,6]:
        record=json.loads((out/'aioi.run.json').read_text());path=out/'aioi.gene_tree.nwk'
        row.update(tree_path=str(path),tree_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),metrics=metrics(parse(Path(d['truth']).read_text()),parse(path.read_text())),latent_metrics=metrics(parse(Path(d['latent']).read_text()),parse(path.read_text())),scores=record['scores'],estimated_model=record['model'],search=record['search'],parameter_diagnostics=record['parameter_diagnostics'],dtlx_initialization=record.get('dtlx_initialization'),seed_diagnostics=record['seed_diagnostics'])
    dump(out/'result.json',row);print(json.dumps({k:row[k] for k in ['dataset','method','status','wall_seconds']}),flush=True);return row


def main():
    p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);p.add_argument('--aioi',type=Path,required=True);p.add_argument('--before',type=Path,default=Path('install-optimized-final/bin/aioi'));p.add_argument('--timeout',type=int,default=60);p.add_argument('--cap',type=int,default=500000);p.add_argument('--limit',type=int)
    o=p.parse_args();base=o.directory.resolve();exe=o.aioi.resolve();before=o.before.resolve()
    assert all(hashlib.sha256((base/f).read_bytes()).hexdigest()==h for f,h in json.loads((base/'input-sha256.json').read_text()).items())
    provenance=base/'provenance.json'
    if provenance.exists():
        pr=json.loads(provenance.read_text());assert all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in pr['executables_and_libraries_sha256'].items())
    rows=[]
    for index,d in enumerate(json.loads((base/'datasets.json').read_text())[:o.limit]):
        methods=d['methods'];offset=index%len(methods);methods=methods[offset:]+methods[:offset]
        for method in methods:
            rows.append(run(d,method,base,before if method=='DTLX_before' else exe,o.timeout,o.cap));dump(base/'results.json',rows)
    print(json.dumps(dict(runs=len(rows),status=dict((s,sum(r['status']==s for r in rows)) for s in sorted({r['status'] for r in rows})))))

if __name__=='__main__':main()
