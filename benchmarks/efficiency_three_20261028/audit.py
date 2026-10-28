"""Independently check source, inventories, schemas, science and memory receipts."""
import collections
import hashlib
import gzip
import importlib.util
import json
import os
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2];DATA=Path('/opt/benchmark/user/repos/aioi')
BASE=DATA/'benchmarks/results/efficiency-three-20261028'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
sys.path[:0]=[str(DATA/'benchmarks/generax'),str(DATA/'.bench-deps/dtlx-python'),str(DATA/'.bench-deps/python')]
import fair_compare as strict
import jsonschema
validator=jsonschema.Draft202012Validator(json.loads((ROOT/'schemas/run.schema.json').read_text()))
diagnostic_validator=jsonschema.Draft202012Validator(dict(type='object',required=['stream_partial_cache_bytes','adaptive_cache_reclaimed'],properties=dict(stream_partial_cache_bytes=dict(type='integer',minimum=0),adaptive_cache_reclaimed=dict(type='boolean')),additionalProperties=False))
checks=collections.Counter();panels={}
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
helper=read(BASE/'five-helper.json')
assert sha(strict.__file__)==helper['sha256']
assert hashlib.sha256(gzip.decompress((ROOT/'benchmarks/efficiency_three_20261028/fair_compare_used.py.gz').read_bytes())).hexdigest()==helper['sha256']
def validate_run(doc,variant):
    if variant not in ['stream','means','adaptive']:
        validator.validate(doc);checks['strict_production_run_schema']+=1;return
    # Preserve the prototype's public-schema failure as a finding. Its two
    # unregistered diagnostics are checked separately; only the remaining
    # common-contract projection can be called production-schema valid.
    errors=list(validator.iter_errors(doc))
    assert len(errors)==1 and list(errors[0].path)==['memory'] and errors[0].validator=='additionalProperties'
    memory=doc['memory'];extra=set(memory)-set(validator.schema['properties']['memory']['properties'])
    assert extra=={'stream_partial_cache_bytes','adaptive_cache_reclaimed'}
    diagnostic_validator.validate({k:memory[k] for k in extra})
    assert memory['stream_partial_cache_bytes']<=memory['limit_bytes']
    common=json.loads(json.dumps(doc))
    for key in extra:common['memory'].pop(key)
    validator.validate(common)
    checks['experimental_raw_production_schema_failure']+=1
    checks['experimental_diagnostics_and_common_contract_projection']+=1
def science(doc):
    d=json.loads(json.dumps(doc))
    for name in ['arguments','git_commit','memory']:d.pop(name,None)
    for name in ['seconds','peak_rss_bytes','backend']:d.get('runtime',{}).pop(name,None)
    for name in ['current_parameter_generation_solves','current_parameter_generation_cache','root_directional_cache']:d.get('solver',{}).pop(name,None)
    p=d.get('parameter_diagnostics') or {}
    for name in list(p):
        if (name.startswith('DTL_') and 'cache' in name) or name in ['DTL_backend_builds','DTL_backend_reuses','DTL_rate_score_reuses','DTL_rate_backend_hits','DTL_rate_score_entry_limit']:p.pop(name)
    def strip(x):
        if isinstance(x,dict):return {k:strip(v) for k,v in x.items() if k!='software_version'}
        if isinstance(x,list):return list(map(strip,x))
        return x
    return json.dumps(strip(d),sort_keys=True,separators=(',',':'),allow_nan=False)
for path in sorted([*BASE.glob('timing-*/attempts.json'),*BASE.glob('profile-*/attempts.json')]):
    rows=read(path);folder=path.parent
    protocol=read(folder/'protocol.json');helper=BASE/'helper-source'/(protocol['measurement_script_sha256']+'.py')
    assert helper.is_file() and sha(helper)==protocol['measurement_script_sha256'];checks['recorded_harness_source']+=1
    for row in rows:
        assert row['status'] not in ['running','not-run'],(folder.name,row)
        run=Path(row['measurement']['folder']);assert strict.inventory(run)==row['inventory'];checks['inference_inventory']+=1
        assert row['command']==read(run/'command.json');checks['recorded_command']+=1
        if row['status'] not in ['success','partial']:
            assert not row.get('signature');continue
        doc=read(run/'aioi.run.json');validate_run(doc,row['variant']);checks['inference_contract_checked']+=1
        if doc['model']['reconciliation']!='none':
            assert abs(doc['final_reconciliation_log_difference'])<=1e-7
            checks['independent_final_reconciliation']+=1
        assert row['scores']==doc['scores'] and row['search']==doc['search']
        m=doc['memory'];assert m==row['memory']
        assert m['planned_peak_bytes']<=m['limit_bytes'] and row['measurement']['process_peak_rss_bytes']<=m['limit_bytes']
        assert 0<m['site_block_patterns']<=m['patterns'] and not m['hard_rss_enforcement'];checks['within_memory_budget']+=1
    exact=returned=complete=0
    for row in rows:
        if row['variant']=='baseline':continue
        before=next(r for r in rows if r['variant']=='baseline' and all(r[k]==row[k] for k in ['cell','method','repeat']))
        if row['status'] not in ['success','partial'] or before['status'] not in ['success','partial']:continue
        returned+=1;a=Path(before['measurement']['folder']);b=Path(row['measurement']['folder'])
        for name in ['aioi.run.json','aioi.diagnostics.json']:assert science(read(a/name))==science(read(b/name)),(folder.name,row,name)
        for name in ['aioi.gene_tree.nwk','aioi.species_quality.used.tsv']:assert (a/name).read_bytes()==(b/name).read_bytes()
        for name in ['aioi.search.jsonl']:
            aa=[science(json.loads(line)) for line in (a/name).read_text().splitlines()];bb=[science(json.loads(line)) for line in (b/name).read_text().splitlines()];assert aa==bb
        exact+=1;checks['independent_exact_pair']+=1;complete+=row['status']==before['status']=='success'
    panels[folder.name]=dict(planned=len(rows),statuses=dict(collections.Counter(x['status'] for x in rows)),returned_pairs=returned,exact_pairs=exact,complete_pairs=complete)
for name in ['probe-v1','probe-v2','probe-v3']:
    folder=BASE/name;summary=read(folder/'summary.json');assert summary['statuses']=={'success':112} and summary['exact']==84
    for row in read(folder/'attempts.json'):
        assert strict.inventory(Path(row['measurement']['folder']))==row['inventory'];checks['probe_inventory']+=1
    checks['probe_exact_pairs']+=84
for variant,path in read(BASE/'engine-paths.json').items():
    # Independently resolve actual LC_RPATH/core-relative CPU plugins, rather
    # than relying on the primary measurement collector's adjacent-file scan.
    actual=strict.engine(Path(path));assert actual['available'];checks['strict_loader_engine']+=1
    for panel in BASE.glob('timing-*/protocol.json'):
        p=read(panel);old=p['engines'].get(variant)
        if old and old['path']==str(Path(path).resolve()):
            assert old['executable_sha256']==actual['executable_sha256']
            assert sorted(old['libraries'].values())==sorted(actual['libraries'].values());checks['strict_loader_match']+=1
for records in sorted([*BASE.glob('build-records*'),*BASE.glob('sanitize-records*')]):
    for folder in records.iterdir():
        receipts=read(folder/'commands.json');assert all(r['exit_code']==0 for r in receipts)
        config=receipts[0]['command'];source=Path(config[config.index('-S')+1])
        manifest=read(folder/'source.json');assert all(sha(source/name)==digest for name,digest in manifest.items());checks['frozen_source_files']+=len(manifest)
        assert '100% tests passed' in (folder/'ctest.log').read_text();checks['passing_ctest_entries']+=1
post=read(BASE/'postchecks/summary.json');assert post['passed']
assert read(BASE/'adaptive-checks-v2/stdout.json')['passed']
bundle=read(ROOT/'aioi_codex_spec_v0.3.0/manifest_sha256.json')['files']
assert all(sha(ROOT/'aioi_codex_spec_v0.3.0'/name)==digest for name,digest in bundle.items())
assert sha(ROOT/'aioi_codex_spec_v0.3.0/manifest_sha256.json')==sha(BASE/'baseline-source/aioi_codex_spec_v0.3.0/manifest_sha256.json')
checks['original_bundle_files']=len(bundle)+1
# The existing independent standing verifier uses this exact strict collector.
spec=importlib.util.spec_from_file_location('standing_verify',ROOT/'benchmarks/dtlx_speed_validation_20261027/verify_five.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
five_variants=[p.name for p in sorted((BASE/'five').iterdir()) if (p/'results.json').is_file()]
for variant in five_variants:
    module.verify(BASE/'five'/variant,BASE/'five'/variant/'audit.json')
    checks['five_method_slots']+=560
baseline_rows={(r['dataset'],r['method'],r['repetition']):r for r in read(BASE/'five/baseline/results.json')}
for variant in [v for v in five_variants if v!='baseline']:
    for row in read(BASE/'five'/variant/'results.json'):
        if not row['method'].startswith('aioi') or row['status']!='success':continue
        before=baseline_rows[(row['dataset'],row['method'],row['repetition'])]
        assert before['status']=='success'
        a=Path(before['folder']);b=Path(row['folder'])
        for name in ['aioi.run.json','aioi.diagnostics.json']:assert science(read(a/name))==science(read(b/name)),(variant,row['dataset'],row['method'],name)
        assert (a/'aioi.gene_tree.nwk').read_bytes()==(b/'aioi.gene_tree.nwk').read_bytes()
        assert [science(json.loads(x)) for x in (a/'aioi.search.jsonl').read_text().splitlines()]==[science(json.loads(x)) for x in (b/'aioi.search.jsonl').read_text().splitlines()]
        checks['five_native_independent_exact_pair']+=1
assert read(BASE/'gc-verification/summary.json')['passed']
assert read(BASE/'product-check/summary.json')['passed']
for name in ['postchecks','gc-verification','product-check']:
    commands=read(BASE/name/'commands.json')
    assert all(r['exit_code']==0 for r in commands)
    checks['successful_validation_commands']+=len(commands)
faults=read(BASE/'product-check/dtlx_cache_failure-sanitizer.log')
assert faults['allocations']==faults['recoveries'] and faults['recoveries']>0
checks['entry_only_and_default_allocation_recoveries']=faults['recoveries']
compaction=read(BASE/'shiro-compacted/evidence.json')
assert compaction['persistent_file_count']==2 and compaction['phase']=='locally-recovered-and-verified-originals-removed'
assert sha(BASE/'shiro-compacted/evidence.tar.gz')==compaction['archive_sha256']
assert read(BASE/'shiro-status.json')['file_count']==2 and not any(x['active'] for x in read(BASE/'shiro-status.json')['jobs'])
summary=dict(passed=True,checks=dict(checks),panels=panels,postchecks=post,gc_verification=read(BASE/'gc-verification/summary.json'),product_check=read(BASE/'product-check/summary.json'),engines={v:strict.engine(Path(p)) for v,p in read(BASE/'engine-paths.json').items()},limits='Original three prototypes fail the production memory schema because of exactly two unregistered diagnostics; that failure is retained and their strictly checked common-contract projection is distinguished from raw production-schema success. The adopted gc/product outputs use the unchanged strict production schema. Timeouts are censored; fixed-work prefixes are not complete ML times. Shirokane follow-up has separate provenance.',shirokane=read(BASE/'shiro-summary.json'))
(BASE/'audit.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(dict(passed=True,checks=dict(checks),panels=panels),indent=2),flush=True)
