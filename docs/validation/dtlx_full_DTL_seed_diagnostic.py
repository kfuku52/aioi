"""Post-primary diagnosis, not a new heldout claim or change to the engine.
Charge actual prior DTL trials and wall time to the same 500000/60 total caps.
"""
import json,subprocess,time
from pathlib import Path
import sys
sys.path.insert(0,str(Path('benchmarks/generax').resolve()))
from trees import parse
from conditions_metrics import metrics
from dtlx_generate import dump
base=Path('benchmarks/results/dtlx-heldout').resolve();rows=json.loads((base/'results.json').read_text());data={d['id']:d for d in json.loads((base/'datasets.json').read_text())};out=base/'full-DTL-seed-diagnostic';out.mkdir();results=[]
for key in ['x1-01-s16-eta0.05-n100-random','x1-01-s16-eta0.05-n500-random']:
    d=next(r for r in rows if r['dataset']==key and r['method']=='DTL');x=next(r for r in rows if r['dataset']==key and r['method']=='DTLX');folder=out/key;folder.mkdir()
    record=json.loads((Path(d['output_directory'])/'aioi.run.json').read_text());rates={k:record['model']['dtl_parameters'][k] for k in ['duplication','transfer','loss']};dump(folder/'fitted-DTL-rates.json',rates)
    cap=500000-d['search']['evaluations'];wall=60-d['wall_seconds'];assert cap>0 and wall>0
    command=json.loads((Path(x['output_directory'])/'command.json').read_text())['argv']
    for option,value in [('--gene-tree',d['tree_path']),('--max-evaluations',str(cap)),('--prefix',str(folder/'aioi'))]:command[command.index(option)+1]=value
    command+=['--dtl-parameters',str(folder/'fitted-DTL-rates.json')];dump(folder/'command.json',dict(argv=command,remaining_wall_seconds=wall,remaining_evaluation_cap=cap,source_DTL_evaluations=d['search']['evaluations'],source_DTL_wall_seconds=d['wall_seconds'],diagnostic_only=True))
    start=time.perf_counter();p=subprocess.run(command,capture_output=True,text=True,timeout=wall);elapsed=time.perf_counter()-start;(folder/'stdout.log').write_text(p.stdout);(folder/'stderr.log').write_text(p.stderr);assert p.returncode==0,p.stderr
    fresh=json.loads(p.stdout);total_evals=d['search']['evaluations']+fresh['search']['evaluations'];total_wall=d['wall_seconds']+elapsed;assert total_evals<=500000 and total_wall<=60
    results.append(dict(dataset=key,default_DTLX_objective=x['scores']['objective_value'],DTL_objective=d['scores']['objective_value'],warm_DTLX_objective=fresh['scores']['objective_value'],objective_gain_over_default=fresh['scores']['objective_value']-x['scores']['objective_value'],default_DTLX_metrics=x['metrics'],DTL_metrics=d['metrics'],warm_DTLX_metrics=metrics(parse(Path(data[key]['truth']).read_text()),parse(fresh['outputs']['gene_tree_newick'])),total_charged_evaluations=total_evals,total_charged_wall_seconds=total_wall,eta=fresh['model']['eta'],diagnostic_only=True))
    print(key,'diagnosed',flush=True)
dump(out/'results.json',results)
