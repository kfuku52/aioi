#!/usr/bin/env python3
"""Repeat the RAM gate against an already-built final integrated Release core."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('build-directory','before','directory'):parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    assert os.environ.get('AIOI_RAM_LOCK_HELD')=='1'
    build=args.build_directory.resolve();out=args.directory.resolve()
    assert 'CMAKE_BUILD_TYPE:STRING=Release' in (build/'CMakeCache.txt').read_text()
    out.mkdir(parents=True,exist_ok=False)
    core,library,binary=(build/path for path in ('libaioi_core.a','lib/libhmsbeagle.1.dylib','aioi'))
    assert all(path.is_file() for path in (core,library,binary,args.before))
    probe=build/('ram_probe_'+hashlib.sha256(str(out).encode()).hexdigest()[:12])
    assert not probe.exists(),'Preserve previous probe artifacts'
    frozen={str(path):sha(path) for path in (core,library,binary,args.before)}
    command=['c++','-std=c++20','-O3','-DNDEBUG','-I'+str(ROOT/'include'),
        str(HERE/'probe.cpp'),str(core),str(library),'-Wl,-rpath,'+str(build/'lib'),'-o',str(probe)]
    with (out/'compile.log').open('w') as log:
        subprocess.run(command,check=True,stdout=log,stderr=subprocess.STDOUT)
    receipt=dict(command=command,inputs=frozen,probe_sha256=sha(probe),
        source_manifest={str(path.relative_to(ROOT)):sha(path) for pattern in ('src/**/*.cpp','include/**/*.hpp') for path in sorted(ROOT.glob(pattern))},
        version=subprocess.check_output([str(binary),'--version'],text=True).strip())
    (out/'build.json').write_text(json.dumps(receipt,indent=2)+'\n')
    subprocess.run([sys.executable,str(HERE/'measure.py'),'--before',str(args.before),
        '--after',str(probe),'--directory',str(out/'paired')],check=True)
    rows=json.loads((out/'paired/summary.json').read_text())
    samples=json.loads((out/'paired/samples.json').read_text())
    assert len(rows)==18 and len(samples)==216 and all(row['status']=='success' for row in samples)
    for row in rows:
        assert row['exact_stdout_pairs']==5
        cpu=row['user_seconds']
        if cpu['baseline'] and cpu['baseline']>=.2:assert cpu['candidate']<=1.10*cpu['baseline'],row
    for index,minimum in ((6,.80),(7,.80),(10,.15),(12,.20),(16,.50),(17,.50)):
        assert rows[index]['peak_rss_bytes']['relative_change']<=-minimum
    assert all(sha(Path(path))==digest for path,digest in frozen.items())
    (out/'verification.json').write_text(json.dumps(dict(status='pass',adopted=[4,6,9,11],
        measured_exact_pairs=90,successful_attempts=216,build=receipt),indent=2)+'\n')
if __name__=='__main__':main()
