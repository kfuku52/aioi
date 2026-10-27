"""Metadata-only whole-command scope, frozen before candidate inference."""
from run import ROOT,HERE,BASE,f

common=f.read(ROOT/'benchmarks/generax/fair_suite.json')
data={d['id']:d for d in f.datasets(common)}
ids=['inside:dtlx-00-eta0.3-n100','inside:dtlx-01-eta0.3-n100',
     'inside:pure-00-eta0.3-n100','inside:msc-01-etaNone-n100']
inputs=[data[i] for i in ids]
old=f.read(ROOT/'benchmarks/sequence_performance_20261026/cli/suite.json')
aa=next(c for c in old['cells'] if c['id']=='aa-lg-i-dl')
paths={k:str((ROOT/v).resolve()) for k,v in aa['paths'].items()}
inputs.append(dict(id='existing-aa8-LG+G4+I',family='existing-aa8',datatype='aa',model='LG+G4+I',paths=paths))
for d in inputs:d['sha256']={k:f.sha(p) for k,p in d['paths'].items()}
suite=dict(selection='Four fixed archived family IDs and the unchanged saved AA8 fixture; metadata only, all DL/DTL/DTLX on every input, no accuracy/outcome selection',
    inputs=inputs,methods=['aioi_DL','aioi_DTL','aioi_DTLX'],config=common,warmups=1,repeats=7,
    timeout_seconds=60,gate=dict(geomean_max=.97,per_cell_max=1.05,peak_rss_max=1.10,independent_confirmation=True),
    exclusions=['arguments','runtime.seconds','runtime.peak_rss_bytes','DTL_rate_cache_peak_accounted_bytes','accounted_bytes','peak_accounted_bytes'],
    scope='Existing performance/regression inputs, not an independent accuracy cohort or equal-consumed-time comparison')
f.dump(HERE/'cli_suite.json',suite)
print('Registered',len(inputs)*3,'complete CLI cells')
