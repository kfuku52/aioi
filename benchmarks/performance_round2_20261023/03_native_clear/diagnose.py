from pathlib import Path
import os,subprocess,json,hashlib
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
r=Path(__file__).resolve().parents[3];out=r/'benchmarks/results/performance-round2-20261023/03_native_clear';base=r/'benchmarks/results/performance-round2-20261023/baseline-build';build=out/'build';p=json.loads((out/'provenance.json').read_text());flags=[p['compiler'],*p['compile_flags'],'-I'+str(out/'source/include')];tokens=p['link_template'];link=[*tokens[1:tokens.index('CMakeFiles/aioi.dir/src/cli/main.cpp.o')],base/'libaioi_core.a',base/'lib/libhmsbeagle.1.dylib','-Wl,-rpath,'+str(base/'lib')];commands=[]
def run(label,args):
 command=list(map(str,args));ret=subprocess.run(command,text=True,capture_output=True);(build/(label+'.stdout')).write_text(ret.stdout);(build/(label+'.stderr')).write_text(ret.stderr);commands.append(dict(label=label,command=command,command_sha256=hashlib.sha256(json.dumps(command).encode()).hexdigest(),exit_code=ret.returncode));(out/'diagnostic-commands.json').write_text(json.dumps(commands,indent=2)+'\n');print(label,ret.returncode,ret.stdout[:300],flush=True);return ret.returncode
if run('build-baseline-allocation',flags+[out/'source/tests/unit/sequence_allocation_tests.cpp']+link+['-o',build/'baseline-allocation']):raise SystemExit(1)
run('baseline-allocation',[build/'baseline-allocation'])
run('baseline-verify',[build/'baseline-driver','verify']);run('candidate-verify',[build/'candidate-driver','verify'])
if run('build-aa_tests',flags+[out/'source/tests/unit/aa_tests.cpp',build/'likelihood.o']+link+['-o',build/'aa_tests']):raise SystemExit(1)
run('aa_tests',[build/'aa_tests'])
equivalence=dict(allocation_stdout_identical=(build/'baseline-allocation.stdout').read_bytes()==(build/'sequence_allocation_tests.stdout').read_bytes(),allocation_stderr_identical=(build/'baseline-allocation.stderr').read_bytes()==(build/'sequence_allocation_tests.stderr').read_bytes(),baseline_allocation=json.loads(json.dumps((build/'baseline-allocation.stdout').read_text())),baseline_candidate_digest_identical=(build/'baseline-verify.stdout').read_bytes()==(build/'candidate-verify.stdout').read_bytes(),commands=commands)
(out/'diagnostic-equivalence.json').write_text(json.dumps(equivalence,indent=2)+'\n');print(json.dumps(equivalence,indent=2))
