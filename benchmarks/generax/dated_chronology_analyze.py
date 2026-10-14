"""Supplemental paired analysis against preserved primary correct-input rows."""
import argparse
import collections
import json
from pathlib import Path
from dated_expanded_analyze import sensitivity,summary
from dated_expanded_study import METHODS

def main():
 p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args();root=a.directory;rows=json.loads((root/'results.json').read_text());families=json.loads((root/'families.json').read_text());names={f['family'] for f in families};baseline=[r for r in json.loads((a.source/'results.json').read_text()) if r['family'] in names and r['condition']=='correct'];assert len(rows)==len(baseline)==144
 effects=[sensitivity(rows+baseline,m,'chronology_error',n,g) for n in [8,16] for m in METHODS for g in [None,'DL','DTL','DTLX','MSC']];groups=[dict(species=n,method=m,**summary([r for r in rows if r['species']==n and r['method']==m],8)) for n in [8,16] for m in METHODS];audit=json.loads((root/'chronology-input-audit.json').read_text());result=dict(statuses=dict(collections.Counter(r['status'] for r in rows)),independent_families=16,additional_independent_families=0,groups=groups,sensitivities=effects,input_errors=audit,scope='metadata first2 per size/regime; paired correct baseline from primary, not new timing; exploratory family bootstrap intervals')
 (root/'analysis.json').write_text(json.dumps(result,indent=2)+'\n');fmt=lambda x:'NA' if x is None else f'{x:.5g}';lines=['# Node-specific chronology-error supplement','',f"16 primary families selected by metadata; 144 additional9-method executions. Statuses: {result['statuses']}. No additional independent families. Internal age order reverses in {sum(x['reversed_internal_age_pairs']>0 for x in audit)}/16 inputs, with {sum(x['reversed_internal_age_pairs'] for x in audit)} reversed node pairs.",'','Positive RF delta is worse; negative root delta is worse. Same20s and6000 counted-evaluation ceilings, not equal work/time. Both endpoints must return a valid tree; failures remain explicit.95% intervals are5000 family bootstrap draws, exploratory without multiplicity adjustment.','', '| Species | Method | success/partial/failed/timeout/late/missing | Outputs/eligible | RF | Root correct/outputs | Wall median s | Peak RSS median MiB |','|---:|---|---|---:|---:|---:|---:|---:|']
 for g in groups:lines.append(f"| {g['species']} | {g['method']} | "+'/'.join(str(x) for x in g['statuses'].values())+f" | {g['outputs']}/{g['eligible']} | {fmt(g['rf'])} | {g['root_correct']}/{g['outputs']} | {fmt(g['median_wall'])} | {fmt(g['median_RSS_MiB'])} |")
 lines+=['','| Species | Method | Regime | RF pairs/families | RF delta (95% interval) | Root delta (95% interval) | RF better/tie/worse |','|---:|---|---|---:|---|---|---|']
 for x in effects:lines.append(f"| {x['species']} | {x['method']} | {x['regime'] or 'all'} | {x['pairs']}/{x['total_families']} | {fmt(x['RF_delta'])} {x['RF_delta_CI']} | {fmt(x['root_delta'])} {x['root_delta_CI']} | {x['RF_better_tie_worse']} |")
 lines+=['','All selected inputs are retained, including inputs with zero reversed nodes. The age perturbation changes both temporal admissibility and durations/origin volume, so a paired accuracy change cannot isolate one of these causes. Root prior and MSC limitations from the primary study remain.']
 a.report.write_text('\n'.join(lines)+'\n');print(json.dumps(result['statuses']))
if __name__=='__main__':main()
