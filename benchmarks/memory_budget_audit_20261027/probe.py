"""Independent frozen-library arithmetic regression and fixed-work counters."""
import argparse,json,os,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);p.add_argument('--epoch',default='');o=p.parse_args();BASE=o.directory.resolve();OUT=BASE/('probe'+('-'+o.epoch if o.epoch else ''));OUT.mkdir(exist_ok=False)
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
results=[]
for variant,build,source in [('before',BASE/'baseline-build',BASE/'baseline-source'),('after',BASE/'release',ROOT)]:
 exe=OUT/variant
 cache=(build/'CMakeCache.txt').read_text().splitlines()
 sdk=next(line.split('=',1)[1] for line in cache if line.startswith('CMAKE_OSX_SYSROOT:'))
 args=['/Library/Developer/CommandLineTools/usr/bin/c++','-O3','-std=c++20','-isysroot',sdk,'-I'+str(source/'include'),str(Path(__file__).with_suffix('.cpp')),str(build/'libaioi_core.a'),str(build/'lib/libhmsbeagle.1.dylib'),'-Wl,-rpath,'+str(build/'lib'),'-o',str(exe)]
 r=subprocess.run(args,capture_output=True,text=True);(OUT/(variant+'-compile.log')).write_text(r.stdout+r.stderr);r.check_returncode()
 r=subprocess.run([str(exe),'limit'],capture_output=True,text=True);(OUT/(variant+'-limit.log')).write_text(r.stdout+r.stderr)
 assert r.returncode==(5 if variant=='before' else 0),(variant,r.returncode,r.stderr)
 if variant=='before':assert 'Memory estimate exceeds addressable size' in r.stderr
 r=subprocess.run([str(exe)],capture_output=True,text=True);r.check_returncode();(OUT/(variant+'.out')).write_text(r.stdout);(OUT/(variant+'-timing.json')).write_text(r.stderr)
 results.append(dict(variant=variant,compile=args,large_limit_exit=5 if variant=='before' else 0))
assert (OUT/'before.out').read_bytes()==(OUT/'after.out').read_bytes()
(OUT/'summary.json').write_text(json.dumps(dict(passed=True,exact_transcript=True,commands=results),indent=2)+'\n')
print('Old SIZE_MAX failure reproduced; fixed planner passed; all root/edge bits identical',flush=True)
