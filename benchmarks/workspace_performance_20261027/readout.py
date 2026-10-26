#!/usr/bin/env python3
"""Publish completed workspace measurements without changing raw observations."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import re
import shutil
import statistics

p=argparse.ArgumentParser(description=__doc__);p.add_argument('--directory',type=Path,required=True);p.add_argument('--output',type=Path);o=p.parse_args()
R=Path(__file__).resolve().parents[2];O=o.directory;E=o.output or R/'docs/validation/workspace-delivery-20261027';E.mkdir(parents=True,exist_ok=True)
def read(path):return json.loads(path.read_text())
def dump(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
if (E/'readout.json').exists():
    assert read(E/'readout.json')['installed_binary_sha256']==sha(O/'release-v2/install/bin/aioi'),'Different execution: choose a fresh --output directory'
def tests(path):
    text=path.read_text();m=re.search(r'(\d+)% tests passed(?:, (\d+) tests failed)? out of (\d+)',text);assert m,path
    failed=int(m[2] or 0);return dict(passed=int(m[3])-failed,failed=failed,total=int(m[3]))
stages={}
for phase,folder in [('release','release-v2'),('safety','safety-v2'),('scalar','scalar')]:
    receipt=read(O/folder/'receipt.json');assert receipt['status']=='pass'
    stages[phase]=dict(receipt=receipt,native=tests(O/folder/'native-tests.log'))
    if phase=='release':stages[phase]['reference']=tests(O/folder/'reference-tests.log')
assert tests(O/'mac-extra-test.log')['failed']==0
mac=(O/'mac-fault-tests.log').read_text()
assert len(re.findall(r'Test .*?Passed',mac))==6
assert 'beagle_compact_allocation_recovery (Not Run)' in mac
decisions=read(O/'kernels/decisions.json');assert all(decisions.values())
cli=read(O/'cli/summary.json');assert len(cli)==3 and all(r['pairs']==7 and not r['differences'] for r in cli)
audit=read(O/'five-audit.json');cache=read(O/'five-cache-audit.json');assert audit['status']=='pass' and cache['status']=='verified'
five=read(O/'five/summary.json');rows=read(O/'five/results.json');assert len(rows)==560
dates=sorted({r['provenance']['timestamp'][:10] for r in rows})
kernel=read(O/'kernels/summary.json');raw=read(O/'kernels/raw.json')
for r in kernel:
    sample=[v for v in raw if v['panel']==r['panel'] and v['cell']==r['cell'] and v['rep']>=0]
    keys=list(r['median_ratio']);r['candidate_median']={k:statistics.median(v[k] for v in sample if v['variant']=='candidate') for k in keys}
result=dict(base=read(O/'base.json'),checks={k:{name:v for name,v in x.items() if name!='receipt'} for k,x in stages.items()},mac_sanitizer=dict(passed=7,failed=0,scope='Six selected tests passed initially; one missing executable was built and passed separately. All original receipts retained.'),decisions=decisions,kernels=kernel,cli=cli,five=five,five_dates=dates,five_statuses=dict(collections.Counter(r['status'] for r in rows)),independent_audit=audit,installed_binary_sha256=sha(O/'release-v2/install/bin/aioi'))
dump(E/'readout.json',result)
for phase,data in stages.items():dump(E/(phase+'-receipt.json'),data['receipt'])
for name in ['native-tests.log','reference-tests.log','installed-version-contract.log']:
    shutil.copy2(O/'release-v2'/name,E/('release-'+name))
for name in ['native-tests.log','receipt.json']:shutil.copy2(O/'safety-v2'/name,E/('linux-sanitizer-'+name))
for name in ['native-tests.log','receipt.json']:shutil.copy2(O/'scalar'/name,E/('scalar-'+name))
for name in ['mac-fault-tests.log','mac-extra-test.log','leak-symbols.log','commands.json','commands-v2.json','commands-v3.json']:
    shutil.copy2(O/name,E/name)
shutil.copy2(O/'safety/native-tests.log',E/'linux-sanitizer-initial-failure.log')
shutil.copy2(O/'safety/receipt.json',E/'linux-sanitizer-initial-receipt.json')
for name in ['protocol-before-calibration.json','protocol.json','commands.json','summary.json','raw.json','decisions.json','allocations.json','binary-inventory.json','optimizer-exact.stdout','optimizer-append.stdout','baseline-sequence-verify.stdout','candidate-sequence-verify.stdout']:
    shutil.copy2(O/'kernels'/name,E/('kernel-'+name))
for name in ['protocol.json','summary.json','attempts.json']:shutil.copy2(O/'cli'/name,E/('cli-'+name))
for name in ['protocol.json','results.json','summary.json','comparison.md']:shutil.copy2(O/'five'/name,E/('five-'+name))
shutil.copy2(O/'five-audit.json',E/'five-audit.json');shutil.copy2(O/'five-cache-audit.json',E/'five-cache-audit.json')
lines=['# Workspace optimization evidence','',f"Baseline {result['base']['base']}, version0.1.20; candidate0.1.21. Release/native {stages['release']['native']['passed']}, reference-enabled {stages['release']['reference']['passed']}, strict Linux ASan/UBSan/LSan {stages['safety']['native']['passed']}, SIMD-OFF {stages['scalar']['native']['passed']}; all required phase receipts pass. Darwin sanitizer allocator/optimizer recovery7/7 cumulatively; initial missing-build receipt retained.",'','## Paired local measurements','', 'Ratios are candidate/baseline paired medians, seven pairs per cell/panel after warmup. CPU/wall/RSS remain separate.','', '| Panel | Cell | Before CPU s | After CPU s | CPU ratio | Wall ratio | RSS ratio | CPU wins |','|---|---|---:|---:|---:|---:|---:|---:|']
for r in kernel:
    m=r['median_ratio'];lines.append(f"| {r['panel']} | {r['cell']} | {r['baseline_median']['cpu_seconds']:.6f} | {r['candidate_median']['cpu_seconds']:.6f} | {m['cpu_seconds']:.6f} | {m[r['wall_metric']]:.6f} | {m['peak_rss_bytes']:.6f} | {r['cpu_wins']}/7 |")
lines+=['','Optimizer objectives are synthetic, and sequence timing uses clean tips on an Apple M2 Max shared macOS host. Exact scientific/work digests match; no cross-platform or maximum-scale performance extrapolation. Process RSS includes the complete driver workspace.','','## Complete CLI','', '| Method | Pairs | Wall ratio | CPU ratio | RSS ratio | Differences |','|---|---:|---:|---:|---:|---:|']
for r in cli:lines.append(f"| {r['method']} | {r['pairs']} | {r['median_wall_ratio']:.6f} | {r['median_cpu_ratio']:.6f} | {r['median_rss_ratio']:.6f} | {len(r['differences'])} |")
lines+=['','One metadata-selected20-gene100-site standing input, all three native models;48 commands including warmups. Scientific JSON/trace/work/status and tree bytes match (float atol1e-8,rtol1e-11). A small one-input timing change is descriptive, not a broad inference claim.','','## Standing five methods','',f"112 inputs/20 families,560 planned, fresh timing dates {', '.join(dates)}, reused {sum(r['reused'] for r in rows)}. Status order success/partial/failed/timeout/missing/other.",'','| Method | Status (planned) | Family-mean RF | Family-mean wall s | Family-mean peak MiB |','|---|---|---:|---:|---:|']
for r in five['methods']:
    status=[r['statuses'].get(k,0) for k in ('success','partial','failed','timeout','missing')];status.append(r['runs']-sum(status));lines.append(f"| {r['method']} | {'/'.join(map(str,status))} ({r['runs']}) | {r['unrooted_rf_normalized']:.6f} | {r['wall_seconds']:.6f} | {r['process_peak_rss_bytes']/2**20:.3f} |")
lines+=['','All methods/inputs are preselected. One worker/repetition,60s whole-command ceilings, native500000 evaluation cap, seed0, SPR radius5. Common ceilings do not imply equal consumed time or likelihood evaluations. Repeated site lengths are not independent families; this is an existing regression cohort. No prior timings are reused. Historical panels and all failed/partial/timeout/missing rows remain in denominators.','','The initial interrupted-creation leak (2784bytes/96 allocations) is retained with symbolized stacks. Scoped resource lists and pending instance ownership fix it; the strict sanitizer rerun retains leak detection and all recovery checks.']
(E/'readout.md').write_text('\n'.join(lines)+'\n')
dump(E/'evidence-inventory.json',{p.name:sha(p) for p in sorted(E.iterdir()) if p.is_file() and p.name!='evidence-inventory.json'})
print('Completed evidence written to',E)
