"""Replay reoptimized grid points and diagnostic starts with dense final scores."""
import json,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path('benchmarks/generax').resolve()))
from conditions_verify import independent_sequence
from dtlx_generate import dump
base=Path('benchmarks/results/dtlx-heldout').resolve();rows=json.loads((base/'results.json').read_text());out=base/'profile-verification';out.mkdir();checks=[];max_ll=0

def replay(record,tree,p,eta):
    inputs=record['inputs'];dump(out/'rates.json',p)
    argv=['install-dtlx/bin/aioi','evaluate','--species-tree',inputs['species_tree']['path'],'--gene-tree',str(tree),'--alignment',inputs['alignment']['path'],'--mapping',inputs['mapping']['path'],'--datatype','dna','--model','JC','--parameter-mode','fixed','--species-units','topology','--dtl-mode','undated','--reconciliation','DTLX','--x-rate',f'fixed:{eta:.17g}','--origin','uniform','--ascertainment','at-least-one','--dtl-parameters',str(out/'rates.json')]
    r=subprocess.run(argv,capture_output=True,text=True);assert r.returncode==0,r.stderr;return json.loads(r.stdout)
for path in sorted((base/'profiles').glob('*.json')):
    row=next(r for r in rows if r['dataset']==path.stem and r['method']=='DTLX');record=json.loads((Path(row['output_directory'])/'aioi.run.json').read_text());points=[p for p in json.loads(path.read_text())['points'] if p['log_reconciliation'] is not None]
    selected=[points[0],points[len(points)//2],points[-1],max(points,key=lambda p:p['log_reconciliation'])]
    for p in selected:
        fresh=replay(record,row['tree_path'],{k:p[k] for k in ['duplication','transfer','loss']},p['eta']);delta=abs(fresh['scores']['log_reconciliation']-p['log_reconciliation']);assert delta<1e-8;max_ll=max(max_ll,delta);checks.append(dict(dataset=path.stem,transfer=p['transfer'],eta=p['eta'],delta=delta))
for folder in sorted((base/'full-DTL-seed-diagnostic').iterdir()):
    if not folder.is_dir():continue
    record=json.loads((folder/'aioi.run.json').read_text());fresh=replay(record,folder/'aioi.gene_tree.nwk',{k:record['model']['dtl_parameters'][k] for k in ['duplication','transfer','loss']},record['model']['eta'])
    assert abs(fresh['scores']['objective_value']-record['scores']['objective_value'])<1e-7
    assert abs(independent_sequence(record,folder/'aioi.gene_tree.nwk')-record['scores']['log_sequence'])<1e-7
    checks.append(dict(dataset=folder.name,warm_start_full_replay=True))
dump(base/'profile-verification.json',dict(status='passed',checks=checks,maximum_reoptimized_grid_delta=max_ll));print(json.dumps(dict(checks=len(checks),maximum_delta=max_ll)))
