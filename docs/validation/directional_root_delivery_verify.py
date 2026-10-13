"""Independent stdlib preservation, aggregate and source-snapshot audit."""
import collections,copy,hashlib,json,math,statistics,tarfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];BASE=ROOT/'benchmarks/results/directional-root-heldout';V=ROOT/'docs/validation';checks=collections.Counter()
def read(p):return json.loads(p.read_text())
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def same(a,b):assert math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-12),(a,b)
p=read(BASE/'protocol.json')
for kind in ['source_sha256','binary_sha256','original_sha256']:
    for name,h in p[kind].items():assert sha(ROOT/name)==h,name;checks[kind]+=1
for name,h in read(BASE/'input-sha256.json').items():assert sha(BASE/name)==h,name;checks['inputs']+=1
with tarfile.open(BASE/'source-snapshot.tar.gz') as archive:
    for m in archive.getmembers():
        if m.isfile():assert hashlib.sha256(archive.extractfile(m).read()).hexdigest()==p['source_sha256'][m.name];checks['snapshot']+=1
original=ROOT/'aioi_codex_spec_v0.3.0'
for name,h in read(original/'manifest_sha256.json')['files'].items():assert sha(original/name)==h;checks['original_manifest']+=1
with zipfile.ZipFile(ROOT/'aioi_codex_spec_v0.3.0.zip') as archive:
    for name in archive.namelist():
        if not name.endswith('/'):assert archive.read(name)==(original/Path(name).relative_to('aioi_codex_spec_v0.3.0')).read_bytes();checks['original_zip']+=1
for study,file in [('root-stream-heldout','preservation-sha256.json'),('root-stream-heldout','five-cache-sha256.json'),('solver-layout-heldout','preservation-sha256.json'),('final-aggregation-heldout','preservation-sha256.json'),('lu-batch-heldout','preservation-sha256.json'),('directional-root-heldout','preservation-sha256.json')]:
    for name,h in read(ROOT/'benchmarks/results'/study/file).items():assert sha(ROOT/name)==h,name;checks[study+':'+file]+=1
a=read(BASE/'analysis.json');work=read(BASE/'equal-work-results.json');assert len(work)==208
assert dict(collections.Counter(r['status'] for r in work))==a['work_statuses']
pairs=collections.defaultdict(dict)
for r in work:pairs[r['dataset']][r['method']]=r
ratios=[];families=collections.defaultdict(list)
for pair in pairs.values():
    x,y=[pair[m] for m in ['baseline','directional']];assert x['total_counted']==y['total_counted']<=60000
    assert x['eta']==y['eta'] and x['metrics']==y['metrics']
    raw=[read(Path(r['folder'])/'aioi.run.json') for r in [x,y]]
    fields=['model','search','outputs','seed_diagnostics','dtlx_initialization','parameter_diagnostics','local_msc','msc_eta']
    states=[copy.deepcopy({k:v[k] for k in fields}) for v in raw]
    for state in states:
        if state['parameter_diagnostics'] is not None:state['parameter_diagnostics'].pop('DTL_rate_cache_peak_accounted_bytes',None)
    assert states[0]==states[1] and raw[0]['scores']==raw[1]['scores']
    for suffix in ['gene_tree.nwk','search.jsonl']:assert (Path(x['folder'])/('aioi.'+suffix)).read_bytes()==(Path(y['folder'])/('aioi.'+suffix)).read_bytes()
    checks['independent_states_scores_tree_trace']+=1
    ratios.append(y['wall_seconds']/x['wall_seconds']);families[x['family']].append(math.log(ratios[-1]));checks['matched_actual_counts']+=1
same(statistics.median(ratios),a['work_median_ratio']);same(math.exp(statistics.mean(statistics.mean(v) for v in families.values())),a['work_family_ratio']['mean'])
walls=read(BASE/'equal-time-results.json');assert len(walls)==416
for method in ['baseline','directional']:
    for field in ['eta','rf','rss','seconds']:
        family=collections.defaultdict(list)
        for r in walls:
            if r['method']!=method:continue
            assert r['status']=='returned' and r['memory_complete'] and r['overrun_seconds']==0
            z=r['eta_absolute_error'] if field=='eta' else r['metrics']['unrooted_rf_normalized'] if field=='rf' else r['process_peak_rss_bytes']/2**20 if field=='rss' else r['wall_seconds']
            if z is not None:family[r['family']].append(z)
        same(statistics.mean(statistics.mean(v) for v in family.values()),a['wall_family_means'][method][field]);checks['wall_family_means']+=1
returns=read(BASE/'return-results.json');assert len(returns)==20
for mode,methods in read(BASE/'return-analysis.json')['panels'].items():
    for method,expected in methods.items():
        rows=[r for r in returns if r['method']==method and r['mode']==mode];assert len(rows)==expected['total']
        assert sum(r['returned_verified'] for r in rows)==expected['returned']
        for status in ['success','partial','timeout','failed']:assert sum(r['status']==status for r in rows)==expected[status]
        checks['return_denominators']+=1
five=read(V/'directional-root-five-summary.json');table=(ROOT/'docs/five_method_comparison.md').read_text()
for m in five['methods']:
    row=next(line for line in table.splitlines() if line.startswith('| '+m['method']+' |'));cells=[c.strip() for c in row.strip('|').split('|')];s=m['statuses']
    assert cells[1]==f"{s.get('success',0)} / {s.get('partial',0)} / {m['runs']-s.get('success',0)-s.get('partial',0)}"
    for idx,value in [(3,m['unrooted_rf_normalized']),(4,m['quartet_error']),(5,m['wall_seconds']),(6,m['process_peak_rss_bytes']/2**20)]:assert cells[idx]==f'{value:.4f}'
    assert cells[7]==('—' if m['eta_absolute_error'] is None else f"{m['eta_absolute_error']:.4f}");checks['five_rows']+=1
out=dict(status='verified',checks=dict(checks),helper_sha256=sha(Path(__file__)))
(V/'directional-root-delivery-verification.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
