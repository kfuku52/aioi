#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,os,subprocess,time
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
r=Path(__file__).resolve().parents[3];here=Path(__file__).resolve().parent;out=r/'benchmarks/results/performance-round2-20261023/01_edge_scratch';base=out.parent/'baseline-build';snap=out.parent/'baseline-source'
flags=['c++','-std=c++20','-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-I'+str(snap/'include'),'-I'+str(r/'.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412')];records=[];attempt=out/'sanitizer-attempts'/str(time.time_ns());attempt.mkdir(parents=True)
for label,cmd in [
 ('sanitizer-object',flags+['-c',str(out/'candidate-source/src/sequence/likelihood.cpp'),'-o',str(out/'candidate-sanitizer.o')]),
 ('sanitizer-driver',flags+[str(here/'driver.cpp'),str(here/'frozen_reference.cpp'),str(out/'candidate-sanitizer.o'),str(base/'libaioi_core.a'),'-L'+str(base/'lib'),'-lhmsbeagle','-Wl,-rpath,'+str(base/'lib'),'-o',str(out/'driver-sanitizer')]),
 ('sanitizer-verify',[str(out/'driver-sanitizer'),'verify'])]:
 start=time.perf_counter();p=subprocess.run(cmd,capture_output=True,text=True);(out/(label+'.log')).write_text(p.stdout+p.stderr);(attempt/(label+'.log')).write_text(p.stdout+p.stderr);records.append(dict(label=label,command=cmd,exit_code=p.returncode,wall_seconds=time.perf_counter()-start));(out/'sanitizer-record.json').write_text(json.dumps(records,indent=2)+'\n');(attempt/'sanitizer-record.json').write_text(json.dumps(records,indent=2)+'\n');print(label,p.returncode,flush=True);p.check_returncode()
(out/'sanitizer-hashes.json').write_text(json.dumps({str(p.relative_to(r)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [here/'sanitizer.py',out/'candidate-sanitizer.o',out/'driver-sanitizer']},indent=2)+'\n')
