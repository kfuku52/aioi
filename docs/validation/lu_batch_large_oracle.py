"""Post-timing numeric audit with the frozen former verifier and a longer watchdog.

These diagnostic outputs never replace the primary60s timeout rows or enter
return-rate/speed estimates. Replay one shared fixed reconciliation fixture and
the returned capped-ML tree/parameters; all three fixed inputs share tree/rates.
"""
import json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'benchmarks/generax'))
from lu_batch_study import EXE,read,dump,sha,frozen
from lu_batch_returns import command
from final_aggregation_agreement import numeric_agreement
from fair_compare import execute,engine
base=ROOT/'benchmarks/results/lu-batch-heldout';frozen(base);cases={c['id']:c for c in read(base/'return-cases.json')};rows=[]
explicit=ROOT/'build-solver-layout/aioi'
old_protocol=read(ROOT/'benchmarks/results/solver-layout-heldout/protocol.json')
assert sha(explicit)==old_protocol['binary_sha256']['build-solver-layout/aioi']
explicit_engine=engine(explicit)
for name in ['evaluate-0','ML-0']:
    c=cases[name];new=read(base/'returns'/name/'batch/aioi.run.json');folder=ROOT/'.validation/lu-batch/large-oracle'/name
    if name=='evaluate-0':args=command(c,'baseline',folder)
    else:
        inputs=ROOT/'.validation/lu-batch/large-oracle/inputs';inputs.mkdir(parents=True,exist_ok=True)
        rates=inputs/'rates.json';dump(rates,{k:new['model']['dtl_parameters'][k] for k in ['duplication','transfer','loss']})
        d=Path(c['directory']);args=[str(EXE['baseline']),'evaluate','--species-tree',str(d/'species.nwk'),
            '--gene-tree',str(base/'returns'/name/'batch/aioi.gene_tree.nwk'),'--alignment',str(d/'alignment.fasta'),
            '--mapping',str(d/'mapping.tsv'),'--species-quality',str(d/'quality.tsv'),'--datatype','dna','--model','JC',
            '--reconciliation','DTLX','--parameter-mode','fixed','--dtl-parameters',str(rates),'--x-rate','fixed:'+repr(new['model']['eta']),
            '--root-support','off','--threads','1']
    args[0]=str(explicit)
    r=execute(args,folder,time.perf_counter()+180);r.update(case=name,diagnostic_only=True,watchdog_seconds=180,primary_status_preserved=True,helper_sha256=sha(Path(__file__)))
    assert r['exit_code']==0,(name,r['status'])
    old=json.loads((folder/'stdout.log').read_text());dump(folder/'oracle.run.json',old)
    r['maximum_score_difference']=numeric_agreement(new['scores'],old['scores'],1e-7)
    dump(folder/'result.json',r);rows.append(r)
    print(json.dumps(dict(case=name,status='verified',max_score_difference=r['maximum_score_difference'])),flush=True)
# Fixed-tree reconciliation is independent of the different DNA alignments.
first=read(base/'returns/evaluate-0/batch/aioi.run.json')
for rep in range(3):
    v=read(base/f'returns/evaluate-{rep}/batch/aioi.run.json')
    for field in ['log_reconciliation','log_ascertainment_correction']:assert v['scores'][field]==first['scores'][field]
dump(ROOT/'docs/validation/lu-batch-large-oracle.json',dict(status='verified',rows=rows,explicit_engine=explicit_engine,primary_results_unchanged=True))
frozen(base)
