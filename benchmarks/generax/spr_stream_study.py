"""Prespecified paired SPR generation study, separate from full inference.

The same executable retains the unchanged materialized spr_neighbors reference.
Every visited candidate is checksummed over its complete ordered node layout.
"""
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import tarfile
import time

ROOT = Path(__file__).resolve().parents[2]
ENV = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1')
WORKLOADS = [(n, shape, radius, 'all') for shape in ['balanced', 'ladder'] for n, radius in [(16, 0), (32, 0), (64, 0), (64, 5), (128, 5)]] + [(128, shape, 5, 'prefix') for shape in ['balanced', 'ladder']]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--build', type=Path, required=True)
    p.add_argument('--directory', type=Path, required=True)
    p.add_argument('--baseline-ref', required=True)
    o = p.parse_args()
    base, build = o.directory.resolve(), o.build.resolve()
    if base.exists():
        p.error('Preserve historical runs; choose a new directory')
    old = subprocess.check_output(['git', 'show', o.baseline_ref + ':src/search/nni.cpp'], cwd=ROOT, text=True)
    current = (ROOT / 'src/search/nni.cpp').read_text()
    def spr_function(text):
        return text[text.index('std::vector<Tree> spr_neighbors('):text.index('std::vector<Tree> root_candidates(')]
    if spr_function(old) != spr_function(current):
        p.error('Materialized SPR reference changed')
    cache = (build / 'CMakeCache.txt').read_text()
    if 'CMAKE_BUILD_TYPE:STRING=Release' not in cache:
        p.error('Measured build must use Release')
    sources = sorted({ROOT / 'CMakeLists.txt', Path(__file__), ROOT / 'benchmarks/spr_stream.cpp', *[f for d in ['src', 'include', 'cmake', 'tests'] for f in (ROOT / d).rglob('*') if f.is_file() and f.suffix in ['.cpp', '.hpp', '.cmake']]})
    binaries = sorted({build / 'aioi', build / 'aioi_spr_stream_benchmark', build / 'libaioi_core.a', *[f for f in (build / 'lib').glob('*') if f.is_file()]})
    hashes = {str(f): sha(f) for f in binaries}
    base.mkdir(parents=True)
    protocol = dict(kind='SPR_generation_and_full_ordered_checksum_not_inference', baseline_commit=subprocess.check_output(['git', 'rev-parse', o.baseline_ref], cwd=ROOT, text=True).strip(),
                    legacy_function_sha256=hashlib.sha256(spr_function(old).encode()).hexdigest(), host=platform.platform(), cpu=subprocess.check_output(['/usr/sbin/sysctl', '-n', 'machdep.cpu.brand_string'], text=True).strip(),
                    repetitions=5, warmups_per_process=1, measured_samples_per_process=1, timeout_seconds=30, workloads=WORKLOADS,
                    order='Alternate legacy/stream by workload and repetition; retain every workload and failure.',
                    timing='Kernel includes iterator/vector initialization, generation, full ordered node checksum and teardown; excludes source-tree creation. Whole-command elapsed and process peak RSS saved. Prefix visits one proposal; legacy still materializes its entire neighborhood.',
                    limitations='One worker, uncontrolled background load/temperature; no full-inference or maximum-scale speed/acceptance claim.',
                    source_sha256={str(f.relative_to(ROOT)): sha(f) for f in sources}, binary_sha256=hashes, cmake_cache_sha256=sha(build / 'CMakeCache.txt'), started=time.strftime('%Y-%m-%dT%H:%M:%S%z'), start_load_average=list(os.getloadavg()))
    dump(base / 'protocol.json', protocol)
    with tarfile.open(base / 'source-snapshot.tar.gz', 'w:gz') as archive:
        for f in sources:
            archive.add(f, arcname=str(f.relative_to(ROOT)))
    subprocess.run(['git', 'archive', '--format=tar', '--output=' + str(base / 'baseline-source.tar'), o.baseline_ref, '--', 'CMakeLists.txt', 'src', 'include', 'cmake', 'tests', 'benchmarks'], cwd=ROOT, check=True)
    rows = []
    for rep in range(protocol['repetitions']):
        for index, (genes, shape, radius, mode) in enumerate(WORKLOADS):
            for method in (['legacy', 'stream'] if (rep + index) % 2 == 0 else ['stream', 'legacy']):
                command = [str(build / 'aioi_spr_stream_benchmark'), method, str(genes), shape, str(radius), mode, '1']
                row = dict(method=method, repetition=rep, genes=genes, shape=shape, radius=radius, mode=mode, command=command, start_load_average=list(os.getloadavg()))
                start = time.perf_counter()
                try:
                    r = subprocess.run(command, capture_output=True, text=True, env=ENV, timeout=30)
                    row.update(status='success' if r.returncode == 0 else 'failed', returncode=r.returncode, stdout=r.stdout, stderr=r.stderr)
                    if r.returncode == 0:
                        try:
                            row['kernel'] = json.loads(r.stdout)
                        except ValueError as exc:
                            row.update(status='failed', error=str(exc))
                except subprocess.TimeoutExpired:
                    row['status'] = 'timeout'
                row['whole_command_seconds'] = time.perf_counter() - start
                rows.append(row)
                dump(base / 'results.json', rows)
    for name, expected in hashes.items():
        if sha(Path(name)) != expected:
            raise RuntimeError('Measured binary changed: ' + name)
    summaries = []
    for genes, shape, radius, mode in WORKLOADS:
        group = [r for r in rows if (r['genes'], r['shape'], r['radius'], r['mode']) == (genes, shape, radius, mode)]
        good = [r for r in group if r['status'] == 'success']
        exact = len(good) == 10 and len({r['kernel']['checksum'] for r in good}) == len({r['kernel']['visited'] for r in good}) == 1
        medians = {name: statistics.median(r['kernel']['samples_seconds'][0] for r in good if r['method'] == name) if any(r['method'] == name for r in good) else None for name in ['legacy', 'stream']}
        memory = {name: statistics.median(r['kernel']['peak_rss_bytes'] for r in good if r['method'] == name) if any(r['method'] == name for r in good) else None for name in ['legacy', 'stream']}
        summaries.append(dict(genes=genes, shape=shape, radius=radius, mode=mode, scheduled=len(group), statuses=dict(collections.Counter(r['status'] for r in group)), exact_outputs=exact, visited=good[0]['kernel']['visited'] if good else None,
                              median_seconds=medians, median_process_peak_rss_bytes=memory, speedup=medians['legacy'] / medians['stream'] if all(medians.values()) else None))
    result = dict(status='verified' if all(r['exact_outputs'] for r in summaries) else 'failed', rows=len(rows), statuses=dict(collections.Counter(r['status'] for r in rows)), protocol_sha256=sha(base / 'protocol.json'), workloads=summaries)
    dump(base / 'summary.json', result)
    print(json.dumps(result))
    if result['status'] != 'verified':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
