#!/usr/bin/env python3
"""Reproduce the unchanged standing five-method panel for the CSUBST study.

Run timing only after builds/tests and other timing have finished. The script
enters the existing shared execution gateway automatically. Audit is a separate
phase so it cannot accidentally overlap subsequent timing experiments.

  python3 benchmarks/csubst_20261026/standing.py build-plan --build NEW_BUILD
  python3 benchmarks/csubst_20261026/standing.py run --aioi NEW_BUILD/aioi
  python3 benchmarks/csubst_20261026/standing.py audit

All paths in emitted commands are absolute; Python packages remain development
dependencies. Existing panels/caches/logs are never overwritten.
"""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
PYTHON = Path('/opt/benchmark/python/bin/python3')
CMAKE = ROOT / '.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake'
CTEST = CMAKE.with_name('ctest')
BEAGLE = ROOT / '.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412'
GATEWAY = ROOT / 'benchmarks/performance_round2_20261023/run_serial.py'
GENERAX = ROOT / '.bench-deps/GeneRax-2.1.3/build-optimized/bin/generax'
BASE = ROOT / 'benchmarks/results/csubst-20261026'
METHODS = ('GeneRax_DL', 'GeneRax_DTL', 'aioi_DL', 'aioi_DTL', 'aioi_DTLX')
STATUSES = ('success', 'partial', 'failed', 'timeout', 'missing', 'unavailable',
            'cache-error', 'late-output')


def environment():
    env = dict(os.environ)
    packages = [str(ROOT / '.bench-deps/python'), str(ROOT / '.bench-deps/dtlx-python')]
    if env.get('PYTHONPATH'):
        packages.append(env['PYTHONPATH'])
    env['PYTHONPATH'] = os.pathsep.join(packages)
    env.update(OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1')
    return env


def dump(path, value):
    with path.open('x') as output:
        output.write(json.dumps(value, indent=2, allow_nan=False) + '\n')


def execute(argv, log):
    print(shlex.join(map(str, argv)), flush=True)
    with log.open('x') as output:
        result = subprocess.run(list(map(str, argv)), cwd=ROOT, env=environment(),
                                stdout=output, stderr=subprocess.STDOUT, check=False)
    if result.returncode:
        raise SystemExit(f'Command exited {result.returncode}; preserved log: {log}')


def readout(base):
    panel = base / 'five'
    protocol = json.loads((panel / 'protocol.json').read_text())
    rows = json.loads((panel / 'results.json').read_text())
    summary = json.loads((panel / 'summary.json').read_text())
    expected = {(d['id'], m, 0) for d in protocol['datasets'] for m in METHODS}
    actual = [(r['dataset'], r['method'], r['repetition']) for r in rows]
    if len(expected) != 560 or len(actual) != len(set(actual)) or set(actual) != expected:
        raise ValueError('Standing panel must retain all112 inputs and all560 method slots')
    statuses = Counter(r['status'] for r in rows)
    detail = dict(inputs=summary['datasets'], families=summary['families'], planned=560,
                  observed=len(rows), statuses={s: statuses[s] for s in STATUSES},
                  reused=sum(r['reused'] for r in rows), common_pairs=summary['common_pairs'],
                  complete_pairs=summary['complete_pairs'], engines=protocol['engines'],
                  config=protocol['config'], host=protocol['host'], methods=summary['methods'])
    detail['statuses'].update({s: n for s, n in statuses.items() if s not in STATUSES})
    lines = ['# CSUBST study: standing five-method regression', '',
             'Existing112 inputs/20 families; one repeat per method. Fresh timings.', '',
             'Common60-second wall ceilings do not match consumed time, CPU or likelihood evaluations.',
             'A pre-existing unrelated one-worker aioi job remains active on this shared host.', '',
             '| Method | Success / partial / failed / timeout / missing / other | Common RF | Family-mean wall s | Peak MiB |',
             '|---|---:|---:|---:|---:|']
    for method in summary['methods']:
        counts = method['statuses']
        numbers = [counts.get(s, 0) for s in ('success', 'partial', 'failed', 'timeout', 'missing')]
        numbers.append(sum(counts.values()) - sum(numbers))
        def number(value, precision=5):
            return '—' if value is None else f'{value:.{precision}f}'
        peak = method['process_peak_rss_bytes']
        lines.append(f"| {method['method']} | {' / '.join(map(str, numbers))} | "
                     f"{number(method['unrooted_rf_normalized'])} | {number(method['wall_seconds'])} | "
                     f"{number(peak / 2**20 if peak is not None else None, 2)} |")
    lines += ['', f"Planned/observed:560/{len(rows)}; reuse:{detail['reused']}; "
              f"common pairs:{detail['common_pairs']}/112; complete pairs:{detail['complete_pairs']}/112.",
              'Family means use equal family weighting after averaging conditions within each family.',
              'This one-repeat regression is separate from paired optimization timings; it establishes no general speed advantage.']
    dump(base / 'five-readout.json', detail)
    with (base / 'five-readout.md').open('x') as output:
        output.write('\n'.join(lines) + '\n')
    print(json.dumps({k: detail[k] for k in ('planned', 'observed', 'statuses', 'reused', 'common_pairs')}))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('phase', choices=('build-plan', 'run', 'audit'))
    parser.add_argument('--base', type=Path, default=BASE)
    parser.add_argument('--aioi', type=Path)
    parser.add_argument('--build', type=Path)
    parser.add_argument('--source', type=Path, default=ROOT)
    args = parser.parse_args()
    if not PYTHON.is_file():
        parser.error(f'Development Python unavailable: {PYTHON}')
    if args.phase == 'build-plan':
        if args.build is None:
            parser.error('--build is required for build-plan')
        source, build = args.source.resolve(), args.build.resolve()
        commands = [[PYTHON, GATEWAY, CMAKE, '-S', source, '-B', build,
                     '-DCMAKE_BUILD_TYPE=Release', '-DBUILD_TESTING=ON',
                     '-DAIOI_BUILD_BENCHMARKS=OFF', '-DAIOI_ENABLE_REFERENCE_TESTS=ON',
                     f'-DPython3_EXECUTABLE={PYTHON}', f'-DAIOI_BEAGLE_SOURCE_DIR={BEAGLE}'],
                    [PYTHON, GATEWAY, CMAKE, '--build', build, '--parallel', '2'],
                    [PYTHON, GATEWAY, CTEST, '--test-dir', build, '--output-on-failure']]
        for command in commands:
            print(shlex.join(map(str, command)))
        print('CTest needs PYTHONPATH=' + shlex.quote(environment()['PYTHONPATH']))
        return
    if os.environ.get('AIOI_ROUND2_LOCK_HELD') != '1':
        os.execve(PYTHON, list(map(str, [PYTHON, GATEWAY, PYTHON, Path(__file__).resolve(), *sys.argv[1:]])), environment())
    base = args.base.resolve()
    if args.phase == 'run':
        if args.aioi is None or not args.aioi.resolve().is_file():
            parser.error('--aioi must name the actual measured executable')
        base.mkdir(parents=True, exist_ok=True)
        for name in ('five', 'five-cache', 'five-run.log', 'five-suite.json'):
            if (base / name).exists():
                parser.error(f'Historical run retained; select a fresh --base: {base / name}')
        cfg = json.loads((ROOT / 'benchmarks/generax/fair_suite.json').read_text())
        cfg.update(description='CSUBST-inspired optimization regression; unchanged standing112 inputs/20 families; all five methods; no outcome selection.',
                   timing_epoch='csubst-20261026-fresh-v1')
        dump(base / 'five-suite.json', cfg)
        execute([PYTHON, ROOT / 'benchmarks/generax/fair_compare.py', '--aioi', args.aioi.resolve(),
                 '--generax', GENERAX, '--suite', base / 'five-suite.json', '--directory', base / 'five',
                 '--cache', base / 'five-cache', '--no-import'], base / 'five-run.log')
        print(f'Timing complete. Run audit after all other timing finishes: {base}')
    else:
        execute([PYTHON, ROOT / 'benchmarks/generax/event_improvement_five_verify.py',
                 '--panel', base / 'five', '--output', base / 'five-audit.json'], base / 'five-audit.log')
        readout(base)


if __name__ == '__main__':
    main()
