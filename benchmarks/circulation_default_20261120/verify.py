"""Verify the final delivery, compare scientific outputs and seal its evidence."""
import gzip
import hashlib
import json
from pathlib import Path
from collections import Counter
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/'docs/validation/circulation-default-20261120'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def families(path):
    with gzip.open(path,'rt') as f:return {r['family']:r for r in map(json.loads,f)}
def main(run):
    study=read(OUT/'run.json')
    summary=read(OUT/'summary.json')
    assert summary['passed'] and study['statuses']=={'success':432}
    assert all(sha(next(p for p in (OUT/name,HERE/name) if p.exists()))==h for name,h in study['sha256'].items())
    final=run/'release-final';safety=run/'safety-final'
    assert read(final/'source-manifest.json')==read(safety/'source-manifest.json')
    for name,h in read(final/'source-manifest.json').items():assert sha(ROOT/name)==h
    for phase,d in [('release',final),('safety',safety)]:
        receipt=read(d/'delivery.json')
        assert receipt['status']=='pass' and all(c['exit_code']==0 for c in receipt['commands'])
        assert receipt['expected_upstream']=='748ad06affe41c1f426355cc284a345df9a3942f'
        (OUT/(phase+'.json')).write_bytes((d/'delivery.json').read_bytes())
    assert read(final/'delivery.json')['binary_sha256']==study['binaries'][1]['executable_sha256']
    assert 'passed' in (run/'final-asan-oracle.log').read_text()
    for name in ('families.jsonl.gz','kernel.json','scale.json','run.json'):
        (OUT/('pre-pattern-reuse-'+name)).write_bytes((run/'first-measurement'/name).read_bytes())
    first=families(OUT/'pre-pattern-reuse-families.jsonl.gz')
    last=families(OUT/'families.jsonl.gz')
    assert first.keys()==last.keys()
    assert all(first[f][k]==last[f][k] for f in last for k in ('auto','joint','reconciliation'))
    (OUT/'source-manifest.json.gz').write_bytes(gzip.compress((final/'source-manifest.json').read_bytes(),mtime=0))
    pri=ROOT/'docs/validation/nonreversible-roots-20261120'
    baseline=json.loads(gzip.decompress((pri/'standing-results.json.gz').read_bytes()))
    results=read(final/'five-standing/results.json')
    key=lambda r:(r['dataset'],r['method'],r['repetition'])
    b={key(r):r for r in baseline}
    assert set(b)=={key(r) for r in results} and len(results)==560
    for r in results:
        assert r['status']=='success' and not r['reused']
        assert all(r[col]==b[key(r)][col] for col in ('tree_sha256','metrics','objective'))
    assert read(OUT/'standing-verification.json')['checks']['complete_cache_inventories']==560
    for n in ('results','protocol','summary'):
        (OUT/('standing-'+n+'.json.gz')).write_bytes(gzip.compress((final/'five-standing'/(n+'.json')).read_bytes(),mtime=0))
    bundle=ROOT/'aioi_codex_spec_v0.3.0';manifest=read(bundle/'manifest_sha256.json')['files']
    assert all(sha(bundle/k)==v for k,v in manifest.items())
    assert read(OUT/'scale.json')['binaries']==study['binaries']
    k=read(OUT/'kernel.json')
    assert len(k['rows'])==48 and max(r['max_error'] for r in k['rows'])<1e-7
    checks=dict(adopt_root_reporting=True,families=432,pattern_reuse_equal_families=432,timing_families=48,
          standing_identical=560,spec_manifest_files=len(manifest),sanitized_scipy_reference='pass',
          before_pattern_reuse_wall_percent=read(run/'first-measurement/kernel.json')['change_percent'],
          receipts={p.name:sha(p) for p in sorted(OUT.iterdir()) if p.name!='checks.json'})
    (OUT/'checks.json').write_text(json.dumps(checks,indent=2)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]))
