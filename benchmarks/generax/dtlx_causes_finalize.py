"""Preserve diagnostic provenance and verify frozen scientific evidence."""
import hashlib
import json
import platform
import tarfile
import zipfile
from pathlib import Path

root = Path.cwd()
out = root / 'benchmarks/results/dtlx-cause-diagnostics'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


old = json.loads((root / 'benchmarks/results/dtlx-heldout/provenance.json').read_text())
native = {name: sha(root / name) == digest for name, digest in old['source_sha256'].items()
          if name.startswith(('src/', 'include/', 'cmake/', 'tests/', 'reference/')) or
          name in ['CMakeLists.txt', 'CMakePresets.json', 'AGENTS.md', 'AIOI_SPEC.md',
                   'CODEX_PROMPT.md', 'LICENSE', 'THIRD_PARTY_NOTICES']}
assert all(native.values())
# The preceding MLMSC-II supplement added external-only lock metadata after the
# primary engine snapshot. Verify that exact addition rather than rewriting it.
with tarfile.open(root / 'benchmarks/results/dtlx-heldout/source-snapshot.tar.gz') as archive:
    before_lock = json.loads(archive.extractfile('dependencies.lock.json').read())
after_lock = json.loads((root / 'dependencies.lock.json').read_text())
changed_lock_keys = [key for key in after_lock if after_lock[key] != before_lock.get(key)]
assert len(changed_lock_keys) == 1
external_key = changed_lock_keys[0]
assert isinstance(after_lock[external_key], list)
assert after_lock[external_key][:-1] == before_lock[external_key]
addition = after_lock[external_key][-1]
assert addition['name'] == 'MLMSC-II' and not addition['linked'] and not addition['shipped']
assert addition['commit'] == 'd4b364521f1a3a67d02edda68a6209912afe6c9e'
binaries = {name: sha(Path(name)) == digest
            for name, digest in old['executables_and_libraries_sha256'].items()}
assert all(binaries.values())
protocol = json.loads((out / 'protocol.json').read_text())
assert sha(root / 'build/libaioi_core.a') == protocol['native_core_archive_sha256']

cohorts = {}
for cohort in ['dtlx-heldout', 'dtlx-mlmsc2-heldout']:
    directory = root / 'benchmarks/results' / cohort
    hashes = json.loads((directory / 'result-sha256.json').read_text())
    checks = {name: sha(directory / name) == digest for name, digest in hashes.items()}
    assert all(checks.values()), [name for name, valid in checks.items() if not valid]
    cohorts[cohort] = dict(files_checked=len(checks), unchanged=True,
                          result_manifest_sha256=sha(directory / 'result-sha256.json'))

bundle = root / 'aioi_codex_spec_v0.3.0'
manifest = json.loads((bundle / 'manifest_sha256.json').read_text())
original = {name: sha(bundle / name) == digest for name, digest in manifest['files'].items()}
with zipfile.ZipFile(root / 'aioi_codex_spec_v0.3.0.zip') as archive:
    archive_checks = {name: (root / name).read_bytes() == archive.read(name)
                      for name in archive.namelist() if not name.endswith('/')}
assert all(original.values()) and all(archive_checks.values())
assert sha(root / 'aioi_codex_spec_v0.3.0.zip') == json.loads(
    (root / 'docs/validation/dtlx-preserved-spec.json').read_text())['archive_sha256']

sources = [root / 'benchmarks/dtlx_causes.cpp', root / 'benchmarks/dtlx_counts_sample.cpp']
sources += sorted((root / 'benchmarks/generax').glob('dtlx_causes*.py'))
sources += [root / 'docs/validation/dtlx_causes_report_data.py']
snapshot = out / 'diagnostic-source-snapshot.tar.gz'
with tarfile.open(snapshot, 'w:gz') as archive:
    for path in sources:
        archive.add(path, arcname=str(path.relative_to(root)))
executables = [out / 'aioi_dtlx_causes', out / 'aioi_counts_sample']
commands = {}
for tag in ['six', 'large', 'gain', 'joint']:
    folder = root / 'benchmarks/results/dtlx-heldout/data/x1-06-s8' if tag == 'six' else Path(
        json.loads((out / f'{tag}-inputs.json').read_text())['directory'])
    command = [str(executables[0]), 'scan', str(folder / 'species.nwk'),
               str(folder / 'mapping.tsv'), str(out / f'{tag}-alignments.tsv'),
               str(out / f'{tag}-trees.tsv'), 'range' if tag == 'six' else 'normal', '22']
    commands[tag] = command
    save(out / f'{tag}-scan.command.json', command)

provenance = dict(
    posthoc=True, production_inference_changed=False, timed_comparison_replaced=False,
    hardware=dict(system=platform.platform(), machine=platform.machine()),
    native_core_archive_sha256=sha(root / 'build/libaioi_core.a'),
    frozen_aioi_sha256=sha(root / 'install-dtlx/bin/aioi'),
    diagnostic_sources_sha256={str(p.relative_to(root)): sha(p) for p in sources},
    diagnostic_executables_sha256={str(p.relative_to(root)): sha(p) for p in executables},
    diagnostic_source_snapshot_sha256=sha(snapshot),
    scan_commands=commands,
    compile_commands=[['/usr/bin/clang++', '-std=c++20', '-O3', '-Wall', '-Wextra', '-Iinclude',
                       str(source.relative_to(root)), 'build/libaioi_core.a',
                       'install-dtlx/lib/libhmsbeagle.dylib',
                       '-Wl,-rpath,' + str(root / 'install-dtlx/lib'), '-o',
                       str(executable.relative_to(root))]
                      for source, executable in zip(sources[:2], executables)],
    native_unchanged=native, frozen_binaries_unchanged=binaries, old_result_cohorts=cohorts,
    original_manifest_unchanged=original, original_zip_bytes_unchanged=archive_checks,
    original_zip_sha256=sha(root / 'aioi_codex_spec_v0.3.0.zip'),
    dependency_lock_primary_snapshot_difference=dict(
        scope='Existing external-only MLMSC-II supplement metadata; not an inference/build dependency change',
        sole_addition=addition, current_sha256=sha(root / 'dependencies.lock.json')),
    mathematical_limits=['All six-tip topologies enumerated; continuous global optima unproved',
                         'Known-parameter and extra-budget diagnostics are not fair superiority comparisons',
                         'Conditional root weights are not parameter-integrated posteriors',
                         'Count-range conditioning is not native product ascertainment'],
)
save(out / 'final-provenance.json', provenance)
evidence = [root / f for f in ['docs/dtlx_failure_causes.md', 'docs/dtlx_evaluation.md',
                              'docs/implementation_status.md', 'README.md',
                              'benchmarks/generax/README.md', 'docs/figures/dtlx-causes.png',
                              'docs/figures/dtlx-causes.pdf']]
evidence += sorted((root / 'docs/validation').glob('dtlx-causes-*.log'))
evidence += [root / 'docs/validation/dtlx-counts-sample-build.log']
save(out / 'evidence-sha256.json', {str(p.relative_to(root)): sha(p) for p in evidence})
hashes = {str(p.relative_to(out)): sha(p) for p in sorted(out.rglob('*'))
          if p.is_file() and p.name != 'result-sha256.json'}
save(out / 'result-sha256.json', hashes)
assert all(sha(out / name) == digest for name, digest in hashes.items())
integrity = dict(status='passed', native_files_checked=len(native), frozen_binary_files_checked=len(binaries),
                 old_result_cohorts=cohorts, specification_manifest_files=len(original),
                 specification_zip_files=len(archive_checks), diagnostic_result_files=len(hashes),
                 diagnostic_manifest_sha256=sha(out / 'result-sha256.json'),
                 figure_visual_inspection='passed; final PNG read with view_image',
                 numerical_verification=json.loads((out / 'verification.json').read_text())['status'],
                 selection_verification=json.loads((out / 'selected-verification.json').read_text())['status'])
save(root / 'docs/validation/dtlx-causes-final-integrity.json', integrity)
print(json.dumps(integrity, indent=2))
