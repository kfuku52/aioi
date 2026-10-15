"""Paired fixed-work kernels, using one common driver and two native builds.

Development only; standard Python library, never called by the native product.
The output directory is immutable and the protocol is saved before measurement.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import tarfile
import time

ROOT = Path(__file__).resolve().parents[1]
ENV = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1')
WORKLOADS = [
    ('parse', 128, 8192),
    ('patterns-repeat', 128, 8192),
    ('patterns-unique', 128, 4096),
    ('transition', 4, 1),
    ('sequence', 32, 64), ('sequence', 64, 256),
    ('edge', 32, 64), ('edge', 64, 256),
    ('nni-balanced', 256, 1), ('nni-balanced', 2048, 1),
    ('nni-ladder', 256, 1), ('nni-ladder', 2048, 1),
]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before', type=Path, required=True, help='Baseline build directory')
    parser.add_argument('--after', type=Path, required=True, help='Changed build directory')
    parser.add_argument('--baseline-ref', required=True, help='Git revision used to build --before')
    parser.add_argument('--directory', type=Path, required=True)
    args = parser.parse_args()
    base = args.directory.resolve()
    if base.exists():
        parser.error('Preserve earlier runs; choose a new directory')
    builds = {name: path.resolve() for name, path in [('before', args.before), ('after', args.after)]}
    configurations = {}
    for name, build in builds.items():
        settings = {}
        for line in (build / 'CMakeCache.txt').read_text().splitlines():
            if line.startswith(('CMAKE_BUILD_TYPE:', 'CMAKE_CXX_COMPILER:', 'CMAKE_CXX_FLAGS:', 'CMAKE_CXX_FLAGS_RELEASE:')):
                key, value = line.split('=', 1)
                settings[key.split(':')[0]] = value
        if settings.get('CMAKE_BUILD_TYPE') != 'Release':
            parser.error('Both measured builds must use Release')
        configurations[name] = settings
    if configurations['before'] != configurations['after']:
        parser.error('Compiler and Release flags must match')
    binaries = {name: path / 'aioi_efficiency_benchmark' for name, path in builds.items()}
    binary_files = sorted({p for build in builds.values() for p in [build / 'aioi_efficiency_benchmark', build / 'aioi', build / 'libaioi_core.a', *(build / 'lib').glob('*')] if p.is_file()})
    hashes = {str(p): sha(p) for p in binary_files}
    sources = sorted({ROOT / 'CMakeLists.txt', Path(__file__), *(ROOT / 'benchmarks').glob('*.cpp'), *[p for d in ['src', 'include', 'cmake', 'tests'] for p in (ROOT / d).rglob('*') if p.is_file() and p.suffix in ['.cpp', '.hpp', '.cmake']]})
    base.mkdir(parents=True)
    protocol = dict(
        kind='paired_fixed_work_kernels_not_full_inference', host=platform.platform(),
        cpu=subprocess.check_output(['/usr/sbin/sysctl', '-n', 'machdep.cpu.brand_string'], text=True).strip(),
        baseline_commit=subprocess.check_output(['git', 'rev-parse', args.baseline_ref], cwd=ROOT, text=True).strip(), build_type='Release', threads=1, repetitions=5,
        workloads=WORKLOADS, timeout_seconds=30,
        design='Both builds use identical driver; alternating before/after order per workload and repetition; one warmup and one measured sample per process; all workloads retained.',
        timing='Kernel steady-clock includes ordered checksum, excludes input construction and BEAGLE setup; full process elapsed also saved. No inference accuracy or 1000-species/10000-gene acceptance claim.',
        binary_sha256=hashes,
        build_configurations=configurations,
        source_sha256={str(p.relative_to(ROOT)): sha(p) for p in sources},
        environment={k: ENV[k] for k in ['OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS']},
        start_load_average=list(os.getloadavg()),
        started=time.strftime('%Y-%m-%dT%H:%M:%S%z'),
    )
    dump(base / 'protocol.json', protocol)
    with tarfile.open(base / 'source-snapshot.tar.gz', 'w:gz') as archive:
        for path in sources:
            archive.add(path, arcname=str(path.relative_to(ROOT)))
    rows = []
    for rep in range(protocol['repetitions']):
        for index, (mode, taxa, sites) in enumerate(WORKLOADS):
            for method in (['before', 'after'] if (rep + index) % 2 == 0 else ['after', 'before']):
                command = [str(binaries[method]), mode, str(taxa), str(sites), '1']
                row = dict(method=method, repetition=rep, mode=mode, taxa=taxa, sites=sites, command=command, start_load_average=list(os.getloadavg()))
                began = time.perf_counter()
                try:
                    process = subprocess.run(command, env=ENV, capture_output=True, text=True, timeout=protocol['timeout_seconds'])
                    row.update(status='success' if process.returncode == 0 else 'failed', returncode=process.returncode, stderr=process.stderr, stdout=process.stdout)
                    if process.returncode == 0:
                        try:
                            row['kernel'] = json.loads(process.stdout)
                        except ValueError as exc:
                            row.update(status='failed', error=str(exc))
                except subprocess.TimeoutExpired:
                    row.update(status='timeout')
                row['whole_command_seconds'] = time.perf_counter() - began
                rows.append(row)
                dump(base / 'results.json', rows)
    for name, expected in hashes.items():
        if sha(Path(name)) != expected:
            raise RuntimeError('Measured binary changed: ' + name)
    summaries = []
    for mode, taxa, sites in WORKLOADS:
        group = [r for r in rows if (r['mode'], r['taxa'], r['sites']) == (mode, taxa, sites)]
        good = [r for r in group if r['status'] == 'success']
        checksums = {r['kernel']['checksum'] for r in good}
        counts = {r['kernel']['operations'] for r in good}
        match = len(good) == 10 and len(checksums) == len(counts) == 1
        medians = {name: statistics.median(r['kernel']['samples_seconds'][0] for r in good if r['method'] == name) if any(r['method'] == name for r in good) else None for name in builds}
        summaries.append(dict(mode=mode, taxa=taxa, sites=sites, scheduled=len(group), success=len(good), exact_outputs=match, medians_seconds=medians, speedup=medians['before'] / medians['after'] if all(medians.values()) else None))
    passed = all(s['exact_outputs'] for s in summaries)
    summary = dict(status='verified' if passed else 'failed', rows=len(rows), successful=sum(r['status'] == 'success' for r in rows), protocol_sha256=sha(base / 'protocol.json'), workloads=summaries)
    dump(base / 'summary.json', summary)
    print(json.dumps(summary))
    if not passed:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
