"""Report completed-command times separately from censored or partial runs."""
from collections import Counter
import json
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
import fair_compare as f
base=ROOT/'benchmarks/results/large-runtime-20261027'
out=ROOT/'docs/validation/large-runtime-20261027';out.mkdir(parents=True,exist_ok=True)
rows=[];panels={}
for name in ['typical-safe-wall','scale-safe-wall']:
    p=base/name;protocol=f.read(p/'protocol.json');data=f.read(p/'results.json')
    audit=f.read(base/(name+'-audit.json'))
    assert audit['status']=='audit-passed'
    panels[name]=dict(protocol_sha256=f.sha(p/'protocol.json'),result_sha256=f.sha(p/'results.json'),
        audit_sha256=f.sha(base/(name+'-audit.json')),config=protocol['config'],
        statuses=dict(Counter(r['status'] for r in data)),audit={k:v for k,v in audit.items() if k!='measurement_provenance'})
    rows.extend(data)
summary=dict(panels=panels,planned=25,statuses=dict(Counter(r['status'] for r in rows)),sizes={})
assert len(rows)==25 and sum(r['reused'] for r in rows)==0
def cell(selected):
    counts=Counter(r['status'] for r in selected)
    return dict(planned=len(selected),statuses=dict(counts),all_success=counts['success']==len(selected),
        median_wall_seconds=statistics.median(r['wall_seconds'] for r in selected),
        median_cpu_seconds=statistics.median(r['cpu_seconds'] for r in selected),
        median_peak_mib=statistics.median(r['process_peak_rss_bytes']/1048576 for r in selected),
        seconds=[r['wall_seconds'] for r in selected],stop_reasons=[r.get('stop_reason') for r in selected])
for id in ['scale:s50-g100','scale:s200-g500','scale:s1000-g10000']:
    selected=[r for r in rows if r['dataset']==id]
    entry=dict(species=selected[0]['species'],genes=selected[0]['genes'],sites=selected[0]['sites'],methods={})
    for method in f.METHODS:entry['methods'][method]=cell([r for r in selected if r['method']==method])
    entry['paired_time_ratios_to_GeneRax_DTL']={}
    for method in ['aioi_DTL','aioi_DTLX']:
        a=[r for r in selected if r['method']==method];g=[r for r in selected if r['method']=='GeneRax_DTL']
        if all(r['status']=='success' for r in a+g):
            by={r['repetition']:r for r in g};entry['paired_time_ratios_to_GeneRax_DTL'][method]=statistics.median(r['wall_seconds']/by[r['repetition']]['wall_seconds'] for r in a)
        else:entry['paired_time_ratios_to_GeneRax_DTL'][method]=None
    summary['sizes'][id]=entry
f.dump(out/'summary.json',summary)
for name in ['registration.json','amendment-safe-wall.json','source-safe/input-sha256.json']:
    f.dump(out/Path(name).name,f.read(base/name))
for name in ['typical-safe-wall','scale-safe-wall']:
    audit=f.read(base/(name+'-audit.json'));audit.pop('measurement_provenance',None);f.dump(out/(name+'-audit.json'),audit)
f.dump(out/'results-compact.json',[{k:r.get(k) for k in ['dataset','method','repetition','status','exit_code','wall_seconds','cpu_seconds','process_peak_rss_bytes','counted_evaluations','stop_reason','key','reused']} for r in rows])
print(json.dumps(summary['sizes'],indent=2))
