#!/usr/bin/env python3
"""Reproduce isolated layout experiments; run through the shared run_serial.py."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import random
import statistics
import subprocess
import shutil
import time

ROOT = Path(__file__).resolve().parents[3]
EXP = Path(__file__).resolve().parent
ORIGINAL = ROOT / 'benchmarks/results/csubst-20261026'
BASE = ROOT / 'benchmarks/results/csubst-20261026-followup'
SOURCE = ORIGINAL / 'baseline-source'
BUILD = ROOT / 'build-csubst-baseline-20261026'
VARIANTS = ('01_aa_propagation', '02_aa_propagation_projection')
CELLS = [dict(id=f'{model}-{tips}-{sites}', datatype=datatype, model=model, tips=tips, sites=sites)
         for datatype, model in [('dna', 'JC'), ('dna', 'GTR+G4+I'), ('aa', 'LG+G4+I')]
         for tips, sites in [(16, 512), (64, 1024)]]


def dump(path, value):
    with path.open('x') as out:
        json.dump(value, out, indent=2, allow_nan=False)
        out.write('\n')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def flags():
    return ['/Library/Developer/CommandLineTools/usr/bin/c++', '-O3', '-DNDEBUG', '-std=c++20',
            '-arch', 'arm64', '-isysroot', '/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk',
            '-Wall', '-Wextra', '-Wpedantic', '-Wconversion', '-Wshadow', '-I'+str(SOURCE/'include'),
            '-I'+str(ROOT/'.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412')]


def run(argv, directory, label):
    argv = list(map(str, argv))
    before = time.monotonic()
    outpath, errpath = directory/(label+'.stdout'), directory/(label+'.stderr')
    with outpath.open('xb') as stdout, errpath.open('xb') as stderr:
        proc = subprocess.Popen(argv, cwd=ROOT, stdout=stdout, stderr=stderr,
            env=dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1'))
        pid, status, usage = os.wait4(proc.pid, 0)
        assert pid == proc.pid
        proc.returncode = os.waitstatus_to_exitcode(status)
    record = dict(label=label, argv=argv, exit_code=proc.returncode, wall_seconds=time.monotonic()-before,
                  cpu_seconds=usage.ru_utime+usage.ru_stime, peak_rss_bytes=usage.ru_maxrss,
                  stdout_sha256=sha(outpath))
    dump(directory/(label+'.receipt.json'), record)
    if proc.returncode:
        raise RuntimeError(f'{label} failed; retained receipt and outputs')
    return record, outpath.read_bytes()


def command(variant, mode, cell, edits, shape='balanced'):
    return [BASE/'tools'/variant, mode, cell['datatype'], cell['model'],
            cell['tips'], cell['sites'], 1, edits, shape]


def build():
    directory=BASE/'tools';directory.mkdir(exist_ok=False)
    shutil.copy2(ORIGINAL/'tools/baseline',directory/'baseline')
    shutil.copy2(ORIGINAL/'tools/replay.o',directory/'replay.o')
    link=['-Wl,-search_paths_first','-Wl,-headerpad_max_install_names','-Wl,-rpath,'+str(BUILD/'lib'),BUILD/'libaioi_core.a',BUILD/'lib/libhmsbeagle.1.dylib']
    for variant in VARIANTS:
        source=BASE/'candidates'/variant/'likelihood.cpp'
        run(flags()+['-c',source,'-o',directory/(variant+'.o')],directory,variant+'-compile')
        run(flags()+[directory/'replay.o',directory/(variant+'.o'),*link,'-o',directory/variant],directory,variant+'-link')
        print('built',variant,flush=True)
    inventory=[SOURCE/'src/sequence/likelihood.cpp',EXP.parent/'contraction_replay.cpp',BUILD/'libaioi_core.a',BUILD/'CMakeFiles/aioi_core.dir/flags.make',BUILD/'lib/libhmsbeagle.1.dylib',BUILD/'lib/libhmsbeagle-cpu.41.so',Path(__file__).resolve(),EXP/'pipeline.py']
    inventory += [p for p in directory.iterdir() if p.is_file() and p.suffix in ('','.o')]
    inventory += list((BASE/'candidates').glob('*/likelihood.cpp'))
    dump(BASE/'experiment-build-manifest.json',{str(p.relative_to(ROOT)):sha(p) for p in inventory})


def verify(variants, stage='verification'):
    directory=BASE/stage
    directory.mkdir(exist_ok=False)
    checks=[]
    for model in ['JC', 'JC+I', 'GTR+G4+I', 'HKY+G8+I', 'LG', 'LG+G4+I', 'WAG+G8+I', 'LG+G16+I']:
        cell=dict(datatype='aa' if model.startswith(('LG','WAG')) else 'dna', model=model,tips=8,sites=24)
        for shape in ['balanced','ladder']:
            _, expected=run(command('baseline','verify',cell,8,shape),directory,model+'-'+shape+'-baseline')
            meta=json.loads(expected.splitlines()[-1])
            for variant in variants:
                label=model+'-'+shape+'-'+variant
                _, actual=run(command(variant,'verify',cell,8,shape),directory,label)
                checks.append(dict(model=model,shape=shape,variant=variant,exact=actual==expected,values=meta['count']))
                dump(directory/(label+'-comparison.json'),checks[-1])
                if actual!=expected:print('REJECT numerical:',model,shape,variant,flush=True)
        print('verified',model,flush=True)
    dump(BASE/(stage+'.json'),checks)


def calibrate():
    directory=BASE/'calibration'
    directory.mkdir(exist_ok=False)
    cells=[]
    for cell in CELLS:
        _, raw=run(command('baseline','measure',cell,8),directory,cell['id'])
        data=json.loads(raw)
        edits=max(8,min(8192,math.ceil(8*1.0/statistics.median(data['seconds']))))
        cells.append(dict(cell,edits=edits))
        print(cell['id'],'edits',edits,flush=True)
    dump(BASE/'cells.json',cells)


def interval(values):
    rng=random.Random(20261026)
    draws=sorted(statistics.median(rng.choices(values,k=len(values))) for _ in range(5000))
    return [draws[125],draws[4874]]


def measure(stage,variants):
    directory=BASE/stage
    directory.mkdir(exist_ok=False)
    cells=json.loads((BASE/'cells.json').read_text())
    planned=[]
    for cell in cells:
        for rep in range(9):
            shift=rep%len(variants)
            for variant in variants[shift:]+variants[:shift]:
                planned.append(dict(cell=cell,variant=variant,rep=rep,
                    order=['baseline',variant] if rep%2==0 else [variant,'baseline']))
    dump(directory/'plan.json',planned)
    records=[]
    for index,pair in enumerate(planned):
        outputs={}
        for variant in pair['order']:
            label=f"{pair['cell']['id']}-{pair['variant']}-{pair['rep']}-{variant}"
            receipt,raw=run(command(variant,'measure',pair['cell'],pair['cell']['edits']),directory,label)
            outputs[variant]=dict(receipt,data=json.loads(raw))
        before,after=outputs['baseline'],outputs[pair['variant']]
        exact=all(before['data'][key]==after['data'][key] for key in ('count','digest','digests','patterns','edits'))
        record=dict(cell=pair['cell']['id'],variant=pair['variant'],rep=pair['rep'],exact=exact,
            kernel_ratio=statistics.median(after['data']['seconds'])/statistics.median(before['data']['seconds']),
            process_wall_ratio=after['wall_seconds']/before['wall_seconds'],
            cpu_ratio=after['cpu_seconds']/before['cpu_seconds'],baseline=before,candidate=after)
        records.append(record)
        dump(directory/(f'pair-{index:03d}.json'),record)
        if not exact:raise RuntimeError('measurement output differs; series retained')
        if index%7==0:print(stage,index+1,'/',len(planned),flush=True)
    summary=[]
    for cell in cells:
        for variant in variants:
            rows=[r for r in records if r['cell']==cell['id'] and r['variant']==variant]
            ratios=[r['kernel_ratio'] for r in rows]
            summary.append(dict(cell=cell['id'],variant=variant,pairs=len(rows),exact=all(r['exact'] for r in rows),
                median_ratio=statistics.median(ratios),bootstrap_median_ci95=interval(ratios),
                process_wall_ratio=statistics.median(r['process_wall_ratio'] for r in rows),
                cpu_ratio=statistics.median(r['cpu_ratio'] for r in rows),
                baseline_seconds=statistics.median(r['baseline']['data']['seconds'][0] for r in rows),
                candidate_seconds=statistics.median(r['candidate']['data']['seconds'][0] for r in rows),
                baseline_peak_rss_bytes=statistics.median(r['baseline']['peak_rss_bytes'] for r in rows),
                candidate_peak_rss_bytes=statistics.median(r['candidate']['peak_rss_bytes'] for r in rows)))
    dump(directory/'summary.json',summary)
    print(json.dumps(summary),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=['build','verify','calibrate','measure'])
    parser.add_argument('--stage',default='selection')
    parser.add_argument('--variants',nargs='+',default=list(VARIANTS))
    args=parser.parse_args()
    if os.environ.get('AIOI_ROUND2_LOCK_HELD')!='1':
        raise SystemExit('Run through performance_round2_20261023/run_serial.py')
    if args.phase=='build':build()
    elif args.phase=='verify':verify(args.variants,'verification' if args.stage=='selection' else args.stage)
    elif args.phase=='calibrate':calibrate()
    else:measure(args.stage,args.variants)


if __name__=='__main__':main()
