"""Verify archived protocols against their Git versions, never rewrite them."""
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

from trees import parse

ROOT = Path(__file__).resolve().parents[2]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    original = ROOT/'aioi_codex_spec_v0.3.0'
    manifest = json.loads((original/'manifest_sha256.json').read_text())
    for name, expected in manifest['files'].items():
        assert sha((original/name).read_bytes()) == expected, name
    with zipfile.ZipFile(ROOT/'aioi_codex_spec_v0.3.0.zip') as archive:
        for name in archive.namelist():
            assert (ROOT/name).read_bytes() == archive.read(name), name
        zip_entries = len(archive.namelist())
    records = []
    for study, version in [('msc-comparison-expanded', '2a0f4e0'), ('msc-unknown-branches', '2ebec1f')]:
        folder = ROOT/'benchmarks/results'/study
        protocol = json.loads((folder/'protocol.json').read_text())
        for name, expected in protocol['source_sha256'].items():
            blob = subprocess.check_output(['git', 'show', version+':'+name], cwd=ROOT)
            assert sha(blob) == expected, (study, version, name)
        for name, expected in protocol['binary_sha256'].items():
            path = ROOT/name
            if study == 'msc-unknown-branches' and name == 'build-coalescent/aioi_msc_unknown_search':
                path = ROOT/'.validation/prior-builds/aioi_msc_unknown_search-2ebec1f'
            assert sha(path.read_bytes()) == expected, (study, name)
        total = 0
        for filename in ['input-sha256.json', 'result-sha256.json']:
            path = folder/filename
            if path.exists():
                for name, expected in json.loads(path.read_text()).items():
                    assert sha((folder/name).read_bytes()) == expected, (study, name)
                    total += 1
        records.append(dict(study=study, frozen_source_version=version, sources=len(protocol['source_sha256']),
                            binaries=len(protocol['binary_sha256']), files=total))
    # Canonicalizing Halton dimensions leaves EVERY archived study prior vector
    # unchanged: those input trees already use canonical species child order.
    datasets = json.loads((ROOT/'benchmarks/results/msc-unknown-branches/datasets.json').read_text())
    folders = sorted({r['directory'] for r in datasets})
    for name in folders:
        nodes, root = parse((ROOT/name/'species.topology.nwk').read_text())
        first = {}; regular = []; canonical = []
        def visit(i, ordered, output):
            children = nodes[i]['children']
            if ordered:
                children = sorted(children, key=lambda c: first[c])
            for c in children:
                visit(c, ordered, output)
            first[i] = min(first[c] for c in children) if children else nodes[i]['label']
            if i != root and children:
                output.append(i)
        visit(root, False, regular);visit(root, True, canonical)
        assert regular == canonical, name
    record = dict(status='passed', original_bundle_files=len(manifest['files']), original_zip_entries=zip_entries,
                  original_zip_sha256=sha((ROOT/'aioi_codex_spec_v0.3.0.zip').read_bytes()),
                  archived_studies=records, archived_unknown_prior_vectors_unchanged_families=len(folders),
                  note='Archived source hashes are checked against their frozen Git version. Current source is allowed to evolve; original protocols remain untouched.')
    (ROOT/'docs/validation/coalescent-integrity.json').write_text(json.dumps(record, indent=2)+'\n')
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
