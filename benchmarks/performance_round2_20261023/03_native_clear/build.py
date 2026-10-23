from pathlib import Path
import os,subprocess,json,hashlib,re,shlex,shutil
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
r=Path(__file__).resolve().parents[3];out=r/'benchmarks/results/performance-round2-20261023/03_native_clear';base=r/'benchmarks/results/performance-round2-20261023/baseline-build';src=out/'source';exp=Path(__file__).resolve().parent
build=out/'build';build.mkdir(exist_ok=True)
if (out/'build-commands.json').exists():
 attempts=out/'build-attempts';attempts.mkdir(exist_ok=True);archive=attempts/('attempt-'+str(len(list(attempts.iterdir()))+1));archive.mkdir()
 for item in [build,out/'build-commands.json',out/'provenance.json',out/'binary-manifest.json']:
  if item.is_dir():shutil.copytree(item,archive/item.name)
  elif item.exists():shutil.copy2(item,archive/item.name)
if not (base/'libaioi_core.a').is_file():
 (out/'baseline-not-ready.json').write_text(json.dumps({'status':'not-ready','required':str(base/'libaioi_core.a')})+'\n')
 raise SystemExit(75)
flags_file=base/'CMakeFiles/aioi_core.dir/flags.make'
flags_text=flags_file.read_text()
compiler=re.search(r'^# compile CXX with (.+)$',flags_text,re.M)[1]
compiler_flags=shlex.split(re.search(r'^CXX_FLAGS = (.*)$',flags_text,re.M)[1])
includes=shlex.split(re.search(r'^CXX_INCLUDES = (.*)$',flags_text,re.M)[1])
flags=[compiler,*compiler_flags,*[x.replace(str(r/'benchmarks/results/performance-round2-20261023/baseline-source/include'),str(src/'include')) for x in includes]]
link_file=base/'CMakeFiles/aioi.dir/link.txt'
link_tokens=shlex.split(link_file.read_text())
link_prefix=link_tokens[1:link_tokens.index('CMakeFiles/aioi.dir/src/cli/main.cpp.o')]
link=[*link_prefix,base/'libaioi_core.a',base/'lib/libhmsbeagle.1.dylib','-Wl,-rpath,'+str(base/'lib')]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
baseline_src=r/'benchmarks/results/performance-round2-20261023/baseline-source'
base_inventory={str(p.relative_to(baseline_src)):sha(p) for p in baseline_src.rglob('*') if p.is_file()}
candidate_inventory={str(p.relative_to(src)):sha(p) for p in src.rglob('*') if p.is_file()}
changed=[k for k in base_inventory if base_inventory[k]!=candidate_inventory.get(k)]
assert changed==['src/sequence/likelihood.cpp'] and base_inventory.keys()==candidate_inventory.keys(),changed
(out/'provenance.json').write_text(json.dumps(dict(compiler=compiler,compile_flags=compiler_flags,link_template=link_tokens,source_diff=changed,baseline_source_manifest_sha256=sha(r/'benchmarks/results/performance-round2-20261023/source-manifest.json'),baseline_core_sha256=sha(base/'libaioi_core.a'),baseline_beagle_sha256=sha(base/'lib/libhmsbeagle.1.dylib'),flags_make_sha256=sha(flags_file),link_txt_sha256=sha(link_file),driver_sha256=sha(exp/'driver.cpp'),build_script_sha256=sha(exp/'build.py'),measurement_script_sha256=sha(exp/'measure.py'),registration_sha256=sha(r/'docs/performance_round2_20261023/03_native_clear/registration.json'),candidate_source_inventory=candidate_inventory),indent=2)+'\n')
commands=[]
def run(label,args):
 p=subprocess.run(list(map(str,args)),text=True,capture_output=True);(build/(label+'.stdout')).write_text(p.stdout);(build/(label+'.stderr')).write_text(p.stderr);commands.append(dict(label=label,command=list(map(str,args)),command_sha256=hashlib.sha256(json.dumps(list(map(str,args))).encode()).hexdigest(),exit_code=p.returncode));(out/'build-commands.json').write_text(json.dumps(commands,indent=2)+'\n');print(label,p.returncode,flush=True);p.check_returncode()
run('candidate-object',flags+['-c',src/'src/sequence/likelihood.cpp','-o',build/'likelihood.o'])
for variant in ['baseline','candidate']:
 objects=[build/'likelihood.o'] if variant=='candidate' else []
 run(variant+'-driver',flags+[exp/'driver.cpp']+objects+link+['-o',build/(variant+'-driver')])
for test in ['sequence_preparation_tests','sequence_branch_tests','sequence_allocation_tests','aa_tests']:
 run('build-'+test,flags+[src/('tests/unit/'+test+'.cpp'),build/'likelihood.o']+link+['-o',build/test])
 run(test,[build/test])
for variant in ['baseline','candidate']:run(variant+'-verify',[build/(variant+'-driver'),'verify'])
assert (build/'baseline-verify.stdout').read_bytes()==(build/'candidate-verify.stdout').read_bytes()
manifest={str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [src/'src/sequence/likelihood.cpp',build/'likelihood.o',build/'baseline-driver',build/'candidate-driver']};manifest['baseline_core']=hashlib.sha256((base/'libaioi_core.a').read_bytes()).hexdigest();(out/'binary-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')

# Caller already owns the study lock; do not invoke run_serial.py recursively.
run("measure-first",["python3",exp/"measure.py"])
