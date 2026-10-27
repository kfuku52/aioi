"""Create compact, inspectable receipts from the preserved experiment records."""
import json
import math
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
import fair_compare as f
base=ROOT/'benchmarks/results/dtlx-speed-validation-20261027'
out=ROOT/'docs/validation/dtlx-speed-validation-20261027';out.mkdir(parents=True,exist_ok=True)
summary={}
for name in ['a-pilot','b-pilot','c-pilot','c-confirmation','c-cli-pilot-v2','c-cli-confirmation','cache',
             'c-audit','final-audit','validation-release','validation-sanitize']:
    path=base/name/'summary.json'
    if not path.exists():
        summary[name]=dict(status='not-run-after-failed-speed-gate' if name=='c-cli-confirmation' else 'not-complete',source=str(path));continue
    doc=f.read(path)
    if name in ['a-pilot','b-pilot','c-pilot','c-confirmation']:
        doc['wall_geometric_mean_of_cell_medians']=math.exp(statistics.mean(math.log(c['wall_seconds_ratio']) for c in doc['cells'].values()))
        doc['maximum_cell_wall_ratio']=max(c['wall_seconds_ratio'] for c in doc['cells'].values())
        doc['maximum_cell_rss_ratio']=max(c['process_peak_rss_bytes_ratio'] for c in doc['cells'].values())
    if (base/name/'attempts.json').exists() and name not in ['c-audit','final-audit']:
        rows=f.read(base/name/'attempts.json')
        if rows and all('measurement' in r and 'cell' in r for r in rows):
            doc['medians']={}
            for cell in dict.fromkeys(r['cell'] for r in rows):
                doc['medians'][cell]={}
                for variant in dict.fromkeys(r['variant'] for r in rows):
                    selected=[r for r in rows if r['cell']==cell and r['variant']==variant and not r['warmup'] and r['status']=='success']
                    if selected:
                        doc['medians'][cell][variant]={k:statistics.median(r['measurement'][k] for r in selected) for k in ['wall_seconds','cpu_seconds','process_peak_rss_bytes']}
    summary[name]=dict(summary=doc,source=str(path),sha256=f.sha(path))
for name in ['five','five-audit']:
    path=base/name/('summary.json' if name=='five' else 'audit.json')
    if path.exists():
        doc=f.read(path)
        if 'measurement_provenance' in doc:
            doc['provenance_records_in_full_audit']=len(doc.pop('measurement_provenance'))
        summary[name]=dict(summary=doc,sha256=f.sha(path),source=str(path))
f.dump(out/'summary.json',summary)
print(json.dumps({k:v.get('summary',{}).get('wall_geomean_ratio',v.get('summary',{}).get('wall_geometric_mean_of_cell_medians')) for k,v in summary.items()},indent=2))
