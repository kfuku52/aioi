#!/usr/bin/env python3
"""Completed DL/DTL/DTLX audit; invoke through run_serial.py."""
from pathlib import Path
import collections
import hashlib
import json
import os
import random
import re
import shlex
import statistics
import subprocess
import sys
import time

assert os.environ.get('AIOI_ROUND2_LOCK_HELD') == '1', 'use run_serial.py'
ROOT = Path(__file__).resolve().parents[3]
OWN = Path(__file__).resolve().parent
OUT = ROOT / 'benchmarks/results/performance-round2-20261023/06_dtl_mixture_storage'
BASE = ROOT / 'benchmarks/results/performance-round2-20261023/baseline-build'
PATCHED = OUT / 'candidate-source/src/reconciliation/undated.cpp'
sys.path.insert(0, str(ROOT / 'benchmarks/generax'))
import fair_compare as fair

def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')

flags = (BASE / 'CMakeFiles/aioi_core.dir/flags.make').read_text()
compiler = re.search(r'^# compile CXX with (.+)$', flags, re.M).group(1)
compile_flags = []
for name in ['CXX_DEFINES', 'CXX_INCLUDES', 'CXX_FLAGS']:
    compile_flags += shlex.split(re.search(r'^' + name + r' = (.*)$', flags, re.M).group(1))
link = shlex.split((BASE / 'CMakeFiles/aioi.dir/link.txt').read_text())
prefix = link[:next(i for i, value in enumerate(link) if value.endswith('.o'))]
main = BASE / 'CMakeFiles/aioi.dir/src/cli/main.cpp.o'
obj = OUT / 'build/candidate-cli-undated.o'
binary = OUT / 'build/candidate-aioi'
commands = [[compiler, *compile_flags, '-c', str(PATCHED), '-o', str(obj)],
    [*prefix, str(main), str(obj), '-o', str(binary), '-Wl,-rpath,' + str(BASE / 'lib'),
     str(BASE / 'libaioi_core.a'), str(BASE / 'lib/libhmsbeagle.1.dylib')]]
builds = []
for cmd in commands:
    p = subprocess.run(cmd, capture_output=True, text=True)
    builds.append(dict(command=cmd, exit_code=p.returncode, stdout=p.stdout, stderr=p.stderr))
    dump(OUT / 'cli-build-commands.json', builds)
    p.check_returncode()

inputs = OUT / 'cli-inputs'
inputs.mkdir(exist_ok=True)
def shape(a, b):
    if b - a == 1:
        return 'g' + str(a) + ':.1'
    m = (a + b) // 2
    return '(' + shape(a, m) + ',' + shape(m, b) + '):.1'
(inputs / 'species.nwk').write_text(shape(0, 4) + ';\n')
(inputs / 'initial.nwk').write_text(shape(0, 8) + ';\n')
(inputs / 'mapping.tsv').write_text('gene\tspecies\n' + ''.join(f'g{i}\tg{i % 4}\n' for i in range(8)))
rng = random.Random(2026102306)
(inputs / 'dna.fasta').write_text(''.join(f'>g{i}\n' + ''.join(rng.choice('ACGT') for _ in range(96)) + '\n' for i in range(8)))
for model in ['DL', 'DTL', 'DTLX']:
    dump(inputs / (model + '-rates.json'), dict(duplication=.02, transfer=0 if model == 'DL' else .01, loss=.3))
binaries = dict(baseline=BASE / 'aioi', candidate=binary)
paths = [PATCHED, OWN / 'cli.py', main, obj, BASE / 'libaioi_core.a', *binaries.values(), *inputs.iterdir()]
dump(OUT / 'cli-manifest.json', dict(hashes={str(p.relative_to(ROOT)): fair.sha(p) for p in paths},
    host=fair.host(), expected_processes=48, expected_measured_pairs=21))
raw = []
summaries = []
for model in ['DL', 'DTL', 'DTLX']:
    for rep in range(-1, 7):
        for mode in (['baseline', 'candidate'] if rep % 2 == 0 else ['candidate', 'baseline']):
            folder = OUT / 'cli' / (model + '-r' + str(rep) + '-' + mode)
            cmd = [str(binaries[mode]), 'infer', '--species-tree', str(inputs / 'species.nwk'),
                '--gene-tree', str(inputs / 'initial.nwk'), '--mapping', str(inputs / 'mapping.tsv'),
                '--alignment', str(inputs / 'dna.fasta'), '--datatype', 'dna', '--model', 'JC',
                '--reconciliation', model, '--parameter-mode', 'fixed', '--dtl-parameters', str(inputs / (model + '-rates.json')),
                '--root-search', 'all', '--root-support', 'off', '--topology-moves', 'nni',
                '--threads', '1', '--seed', '0', '--max-rounds', '100', '--max-evaluations', '100000',
                '--prefix', str(folder / 'aioi')]
            if model == 'DTLX':
                cmd += ['--x-rate', 'fixed:0.37']
            measurement = fair.execute(cmd, folder, time.perf_counter() + 120)
            row = dict(model=model, rep=rep, mode=mode, warmup=rep == -1, **measurement)
            raw.append(row)
            dump(OUT / 'cli-raw.json', raw)
            print(model, rep, mode, row['status'], flush=True)
    ratios = []
    differences = []
    for rep in range(7):
        pair = {r['mode']: r for r in raw if r['model'] == model and r['rep'] == rep}
        if not all(r['status'] == 'success' for r in pair.values()):
            differences.append(dict(rep=rep, failure='incomplete pair'))
            continue
        ratios.append(pair['candidate']['wall_seconds'] / pair['baseline']['wall_seconds'])
        records = [fair.read(Path(pair[mode]['folder']) / 'aioi.run.json') for mode in ['baseline', 'candidate']]
        for value in records:
            for name in ['runtime', 'arguments', 'outputs', 'local_msc_profile_seconds', 'git_commit']:
                value.pop(name, None)
        if records[0] != records[1]:
            differences.append(dict(rep=rep, fields=[name for name in set(records[0]) | set(records[1]) if records[0].get(name) != records[1].get(name)]))
        for suffix in ['gene_tree.nwk', 'search.jsonl']:
            files = [Path(pair[mode]['folder']) / ('aioi.' + suffix) for mode in ['baseline', 'candidate']]
            if files[0].exists() != files[1].exists() or files[0].exists() and files[0].read_bytes() != files[1].read_bytes():
                differences.append(dict(rep=rep, file=suffix))
    summary = dict(model=model, expected_measured_pairs=7, successful_pairs=len(ratios),
        science_tree_trace_identical=not differences, differences=differences, paired_wall_ratios=ratios,
        median_paired_wall_ratio=statistics.median(ratios) if ratios else None,
        status_counts=dict(collections.Counter(r['status'] for r in raw if r['model'] == model)))
    for mode in binaries:
        samples = [r for r in raw if r['model'] == model and r['mode'] == mode and not r['warmup'] and r['status'] == 'success']
        summary[mode] = {key: statistics.median(r[key] for r in samples) if samples else None for key in
            ['wall_seconds', 'cpu_seconds', 'process_peak_rss_bytes']}
    summaries.append(summary)
    dump(OUT / 'cli-results.json', summaries)
