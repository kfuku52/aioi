"""Freeze supplementary measurement corrections without replacing primary data."""
import copy
import hashlib
import json
import shutil
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRIMARY = ROOT / 'benchmarks/results/recipient-nni-heldout'
FOLLOW = ROOT / 'benchmarks/results/recipient-nni-followup'
CHANGED = {'benchmarks/nni_stream.cpp', 'benchmarks/generax/fair_compare.py'}


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


assert not FOLLOW.exists(), 'Keep any previous supplementary measurements'
primary = json.loads((PRIMARY / 'protocol.json').read_text())
with tarfile.open(PRIMARY / 'source-snapshot.tar.gz') as archive:
    for member in archive.getmembers():
        if member.isfile():
            assert hashlib.sha256(archive.extractfile(member).read()).hexdigest() == \
                primary['source_sha256'][member.name]
for name, expected in primary['source_sha256'].items():
    if name not in CHANGED:
        assert sha(ROOT / name) == expected, name
for kind in ['binary_sha256', 'original_sha256']:
    for name, expected in primary[kind].items():
        assert sha(ROOT / name) == expected, name
for name, expected in json.loads((PRIMARY / 'input-sha256.json').read_text()).items():
    assert sha(PRIMARY / name) == expected, name
assert not (PRIMARY / 'nni-results.json').exists(), 'Review any earlier isolation evidence'
FOLLOW.mkdir(parents=True)
follow = copy.deepcopy(primary)
changes = {}
for name in sorted(CHANGED):
    before, after = primary['source_sha256'][name], sha(ROOT / name)
    assert before != after
    changes[name] = dict(before=before, after=after)
    follow['source_sha256'][name] = after
nni = ROOT / 'build-recipient-nni/aioi_nni_stream_benchmark'
follow['binary_sha256'][str(nni.relative_to(ROOT))] = sha(nni)
follow['supplementary_scope'] = (
    'Post-primary profiles and corrected NNI-only isolation. Product/core/library '
    'hashes, primary protocol/snapshot and all primary inputs remain unchanged. '
    'Only the NNI isolation iterator and suite-dependent report/provenance labels '
    'were corrected. No primary timing or scientific output was replaced.')
dump(FOLLOW / 'protocol.json', follow)
dump(FOLLOW / 'amendment.json', dict(
    primary_protocol_sha256=sha(PRIMARY / 'protocol.json'),
    primary_snapshot_sha256=sha(PRIMARY / 'source-snapshot.tar.gz'),
    source_changes=changes,
    excluded_isolation_binary=dict(
        path='benchmarks/results/recipient-nni-heldout/excluded/nni-stream-wrong-kind-binary',
        sha256=sha(PRIMARY / 'excluded/nni-stream-wrong-kind-binary')),
    pre_correction_isolation_measurements=0,
    reasons={
        'benchmarks/nni_stream.cpp': 'Supplementary NNI benchmark used RootCandidates; use NniCandidates.',
        'benchmarks/generax/fair_compare.py': 'Label explicit source manifests from suite metadata instead of a hard-coded regression cohort.'}))
(FOLLOW / 'data').symlink_to(PRIMARY / 'data', target_is_directory=True)
for filename in ['scales.json', 'input-sha256.json']:
    shutil.copy(PRIMARY / filename, FOLLOW / filename)
with tarfile.open(FOLLOW / 'source-snapshot.tar.gz', 'w:gz') as archive:
    for name in follow['source_sha256']:
        archive.add(ROOT / name, arcname=name)
print(json.dumps(dict(status='frozen', changed_sources=sorted(CHANGED),
                      product_binaries_unchanged=True, primary_inputs_unchanged=True)))
