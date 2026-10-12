"""Development regressions selected from the archived stress study; not heldout."""
import argparse,json
from pathlib import Path
from conditions_run import run
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--aioi',type=Path,required=True);p.add_argument('--large-only',action='store_true');o=p.parse_args()
source=Path('benchmarks/results/generax-expanded').resolve();base=o.output.resolve();base.mkdir(parents=True,exist_ok=True)
datasets=json.loads((source/'datasets.json').read_text());verification=json.loads((source/'verification.json').read_text())
misses={r['dataset'] for r in json.loads((source/'findings.json').read_text())['search_misses_classified']}
selected=[d for d in datasets if d['id'] in misses or d['suite']=='size' and d['species']>=32 or d['suite']=='substitution' and d['model']=='GTR+G4']
if o.large_only:selected=[d for d in selected if d['suite']=='size']
(base/'selected.json').write_text(json.dumps(selected,indent=2)+'\n');rows=[]
for d in selected:
    rows.append(run(d,'aioi',0,base,o.aioi.resolve(),Path('.bench-deps/GeneRax-2.1.3/build-assert/bin/generax').resolve(),60))
    (base/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
print(json.dumps(dict(runs=len(rows),statuses={s:sum(r['status']==s for r in rows) for s in {r['status'] for r in rows}})))
