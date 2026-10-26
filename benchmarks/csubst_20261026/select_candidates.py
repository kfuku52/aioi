#!/usr/bin/env python3
"""Hold one serialization lease across baseline tests, build, checks and selection."""
import difflib
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
EXP=Path(__file__).resolve().parent
BASE=ROOT/'benchmarks/results/csubst-20261026'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1', 'use run_serial.py'

def run(args,log):
    with (BASE/log).open('x') as out:
        subprocess.run(list(map(str,args)),cwd=ROOT,stdout=out,stderr=subprocess.STDOUT,check=True)

queued=BASE/'baseline-tests.log'
if queued.exists():
    assert queued.stat().st_size==0, 'prior baseline test output exists'
    queued.rename(BASE/'baseline-tests-queued-cancelled.log')
run([ROOT/'.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/ctest',
     '--test-dir',ROOT/'build-csubst-baseline-20261026','--output-on-failure'],'baseline-tests.log')
run([sys.executable,EXP/'experiment.py','build'],'experiment-build.log')
run([sys.executable,EXP/'experiment.py','verify','--variants',
     '01_propagation','02_row_schedule','03_projection','99_combined'],'verify.log')
checks=json.loads((BASE/'verification.json').read_text())
eligible=[v for v in ('01_propagation','02_row_schedule','03_projection')
          if all(r['exact'] for r in checks if r['variant']==v)]
(BASE/'numerical-gate.json').write_text(json.dumps({'eligible':eligible,'checks':checks},indent=2)+'\n')
if not eligible:raise SystemExit('All candidates fail numerical gate; no timing')
run([sys.executable,EXP/'experiment.py','calibrate'],'calibrate.log')
run([sys.executable,EXP/'experiment.py','measure','--variants',*eligible],'selection.log')
print('Selection finished; inspect preserved summaries before confirmation.')
summary=json.loads((BASE/'selection/summary.json').read_text())
def passes(rows):
    return (all(r['median_ratio']<=1.05 for r in rows)
            and any(r['median_ratio']<=.95 and r['bootstrap_median_ci95'][1]<1 for r in rows))
passing=[v for v in eligible if passes([r for r in summary if r['variant']==v])]
decision={'selection_passing':passing,'confirmation_status':'not-required-no-passing-candidate'}
if passing:
    selected=passing[0]
    if len(passing)>1:
        original=(BASE/'baseline-source/src/sequence/likelihood.cpp').read_text()
        lines=original.splitlines(True);edits=[]
        for variant in passing:
            changed=(BASE/'contraction-variants'/variant/'likelihood.cpp').read_text().splitlines(True)
            for tag,a,b,c,d in difflib.SequenceMatcher(None,lines,changed,autojunk=False).get_opcodes():
                if tag!='equal':edits.append((a,b,changed[c:d]))
        edits.sort(key=lambda e:e[0])
        assert all(edits[i-1][1]<=edits[i][0] for i in range(1,len(edits)))
        combined=list(lines)
        for a,b,replacement in reversed(edits):combined[a:b]=replacement
        content=''.join(combined);selected='98_selected'
        folder=BASE/'contraction-variants'/selected;folder.mkdir(exist_ok=False)
        source=folder/'likelihood.cpp';source.write_text(content)
        (folder/'candidate.patch').write_text(''.join(difflib.unified_diff(lines,combined,
            fromfile='a/src/sequence/likelihood.cpp',tofile='b/src/sequence/likelihood.cpp')))
        import experiment as e
        directory=BASE/'tools'
        e.run(e.flags()+['-c',source,'-o',directory/(selected+'.o')],directory,selected+'-compile')
        e.run(e.flags()+[directory/'replay.o',directory/(selected+'.o'),
            '-Wl,-search_paths_first','-Wl,-headerpad_max_install_names',
            '-Wl,-rpath,'+str(e.BUILD/'lib'),e.BUILD/'libaioi_core.a',e.BUILD/'lib/libhmsbeagle.1.dylib',
            '-o',directory/selected],directory,selected+'-link')
        run([sys.executable,EXP/'experiment.py','verify','--stage','selected-verification',
             '--variants',selected],'selected-verify.log')
        selected_checks=json.loads((BASE/'selected-verification.json').read_text())
        assert all(r['exact'] for r in selected_checks), 'combined numerical failure; reject'
    decision.update(selected_variant=selected,confirmation_status='pending',selected_source_sha256=
        hashlib.sha256((BASE/'contraction-variants'/selected/'likelihood.cpp').read_bytes()).hexdigest())
    (BASE/'selection-decision.json').write_text(json.dumps(decision,indent=2)+'\n')
    run([sys.executable,EXP/'experiment.py','measure','--stage','confirmation','--variants',selected],
        'confirmation.log')
    confirmation=json.loads((BASE/'confirmation/summary.json').read_text())
    decision['confirmation_status']='pass' if passes(confirmation) else 'reject'
(BASE/'selection-decision.json').write_text(json.dumps(decision,indent=2)+'\n')
print(json.dumps(decision),flush=True)
