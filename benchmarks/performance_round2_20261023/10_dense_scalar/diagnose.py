from pathlib import Path
import hashlib,json,os,re,shlex,subprocess
r=Path(__file__).resolve().parents[3];out=r/'benchmarks/results/performance-round2-20261023/10_dense_scalar';f=r/'benchmarks/results/performance-round2-20261023/baseline-source'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
flags=(r/'benchmarks/results/performance-round2-20261023/baseline-build/CMakeFiles/aioi_core.dir/flags.make').read_text();opts=shlex.split(re.search('^CXX_FLAGS = (.*)$',flags,re.M).group(1))+shlex.split(re.search('^CXX_INCLUDES = (.*)$',flags,re.M).group(1))
commands=[]
for policy in ['baseline','candidate']:
 source=out/'attempt01_bit_mismatch'/(policy+'_dense_lu.cpp');assembly=out/(policy+'_attempt01.s');cmd=['/Library/Developer/CommandLineTools/usr/bin/c++',*opts,'-S',str(source),'-o',str(assembly)]
 p=subprocess.run(cmd,capture_output=True,text=True);(out/(policy+'_assembly.stderr')).write_text(p.stderr);commands.append(dict(command=cmd,exit_code=p.returncode));p.check_returncode()
(out/'diagnosis_commands.json').write_text(json.dumps(commands,indent=2)+'\n')
