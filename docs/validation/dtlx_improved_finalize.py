"""Final provenance/integrity without altering frozen comparison evidence."""
import hashlib
import json
import tarfile
import zipfile
from pathlib import Path

root = Path.cwd()
base = root / 'benchmarks/results/dtlx-improved-heldout'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def save(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n')


provenance = json.loads((base / 'provenance.json').read_text())
assert all(sha(root / p) == digest for p, digest in provenance['source_sha256'].items())
assert all(sha(Path(p)) == digest for p, digest in provenance['executables_and_libraries_sha256'].items())
assert all(sha(base / p) == digest for p, digest in json.loads((base / 'input-sha256.json').read_text()).items())
old = json.loads((root / 'benchmarks/results/dtlx-heldout/provenance.json').read_text())
assert all(sha(Path(p)) == digest for p, digest in old['executables_and_libraries_sha256'].items())
old_cohorts = {}
for name in ['dtlx-heldout', 'dtlx-mlmsc2-heldout', 'dtlx-cause-diagnostics']:
    folder = root / 'benchmarks/results' / name
    entries = json.loads((folder / 'result-sha256.json').read_text())
    assert all(sha(folder / p) == digest for p, digest in entries.items())
    old_cohorts[name] = dict(files=len(entries), unchanged=True)
assert sha(root / 'build/libaioi_core.a') == json.loads(
    (root / 'benchmarks/results/dtlx-cause-diagnostics/protocol.json').read_text())['native_core_archive_sha256']
bundle = root / 'aioi_codex_spec_v0.3.0'
original = json.loads((bundle / 'manifest_sha256.json').read_text())['files']
assert all(sha(bundle / p) == digest for p, digest in original.items())
with zipfile.ZipFile(root / 'aioi_codex_spec_v0.3.0.zip') as archive:
    zipped = [name for name in archive.namelist() if not name.endswith('/')]
    assert all((root / p).read_bytes() == archive.read(p) for p in zipped)

verification = json.loads((base / 'verification.json').read_text())
rf = json.loads((base / 'independent-RF-verification.json').read_text())
assert verification['status'] == rf['status'] == 'passed'
rows = json.loads((base / 'results.json').read_text())
assert len(rows) == 832 and all('metrics' in r for r in rows)
ind = {(r['dataset'], r['method']): r for r in rows}
data = json.loads((base / 'datasets.json').read_text())
comparison = {}
for method in ['X', 'X_penalty']:
    delta = [ind[(d['id'], method)]['scores']['log_sequence'] + ind[(d['id'], method)]['scores']['log_reconciliation'] -
             ind[(d['id'], 'X_before')]['scores']['objective_value'] for d in data]
    distances = [ind[(d['id'], method)]['metrics']['unrooted_rf_normalized'] -
                 ind[(d['id'], 'X_before')]['metrics']['unrooted_rf_normalized'] for d in data]
    comparison[method] = dict(pairs=len(delta), higher_raw=sum(v > 1e-6 for v in delta),
                              same_raw=sum(abs(v) <= 1e-6 for v in delta), lower_raw=sum(v < -1e-6 for v in delta),
                              RF_better=sum(v < -1e-9 for v in distances),
                              RF_same=sum(abs(v) <= 1e-9 for v in distances), RF_worse=sum(v > 1e-9 for v in distances))

files = [root / p for p in ['README.md', 'benchmarks/generax/README.md', 'docs/model.md',
                          'docs/implementation_status.md', 'docs/dtlx_improvements.md']]
files += sorted((root / 'docs/validation').glob('dtlx-improved-*'))
files += sorted((root / 'docs/validation').glob('dtlx_improved_*.py'))
files += sorted((root / 'docs/figures').glob('dtlx-improved*'))
snapshot = base / 'final-report-evidence.tar.gz'
with tarfile.open(snapshot, 'w:gz') as archive:
    for p in files:
        if p.is_file():
            archive.add(p, arcname=str(p.relative_to(root)))
save(base / 'final-provenance.json', dict(frozen_inference_unchanged=True,
                                        aioi_sha256=sha(root / 'install-dtlx-improved/bin/aioi'),
                                        original_frozen_binaries_unchanged=True,
                                        original_core_archive_unchanged=True, old_result_archives=old_cohorts,
                                        original_bundle_manifest_files=len(original), original_zip_files=len(zipped),
                                        report_and_supplement_sources_sha256={str(p.relative_to(root)): sha(p) for p in files if p.is_file()},
                                        report_evidence_archive_sha256=sha(snapshot),
                                        comparisons_to_old_all_emitted=comparison,
                                        scientific_limits='Conditional null calibration and root weights; '
                                        'no general accuracy/speed advantage, global optimum, integrated support or full MSC claim',
                                        figure_visual_inspection='all-emitted common-input PNG inspected with view_image'))
for name in ['dtlx-improved-calibration', 'dtlx-improved-regressions', 'dtlx-improved-heldout']:
    folder = root / 'benchmarks/results' / name
    hashes = {str(p.relative_to(folder)): sha(p) for p in sorted(folder.rglob('*')) if p.is_file() and p.name != 'result-sha256.json'}
    save(folder / 'result-sha256.json', hashes)
    assert all(sha(folder / name) == digest for name, digest in hashes.items())
integrity = dict(status='passed', old_result_archives=old_cohorts, specification_files=len(original),
                 specification_zip_files=len(zipped), native_frozen_source_unchanged=True,
                 native_frozen_binary_unchanged=True, old_frozen_binaries_unchanged=True,
                 dense_replays=verification['replays'], independent_RF_checks=rf['checks'],
                 aioi_sha256=sha(root / 'install-dtlx-improved/bin/aioi'),
                 result_manifest_sha256=sha(base / 'result-sha256.json'))
save(root / 'docs/validation/dtlx-improved-final-integrity.json', integrity)
print(json.dumps(integrity, indent=2))
