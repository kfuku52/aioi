"""Rebuild the AA-only guard, refresh exact-key panels, independently audit science."""
from pathlib import Path
import fcntl,hashlib,importlib.util,json,os,shutil,subprocess,sys
root=Path(__file__).resolve().parents[2];b=root/'benchmarks/results/intel-native-leaf-20261025';old=root/'benchmarks/results/intel-beagle-compact-20261025';data=Path('/opt/benchmark/user/repos/aioi');locks=[]
for name in ['performance-adoption-20261022','performance-round2-20261023']:
 f=(data/'benchmarks/results'/name/'execution.lock').open('a+');fcntl.flock(f,fcntl.LOCK_EX);locks.append(f)
assert json.loads((b/'local-complete.json').read_text())['status']=='pass'
sys.path[:0]=[str(root/'benchmarks/generax'),str(root/'docs/validation'),str(data/'docs/validation')]
import fair_compare as current
prefix=b/'candidate-install';engine_before=current.engine(prefix/'bin/aioi');cmake=data/'.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake';commands=[]
def run(name,cmd):
 with (b/(name+'.log')).open('x') as log:p=subprocess.run(list(map(str,cmd)),cwd=root,stdout=log,stderr=subprocess.STDOUT)
 commands.append(dict(name=name,command=list(map(str,cmd)),exit_code=p.returncode));print(name,p.returncode,flush=True)
 if p.returncode:raise SystemExit(p.returncode)
run('v3-mac-build',[cmake,'--build',b/'candidate-mac','--parallel','2']);run('v3-mac-exact',[cmake.with_name('ctest'),'--test-dir',b/'candidate-mac','--output-on-failure','-R','native_leaf_projection_exact']);run('v3-install',[cmake,'--install',b/'candidate-mac','--prefix',prefix]);engine_after=current.engine(prefix/'bin/aioi');same=engine_before==engine_after
(b/'v3-engine-equivalence.json').write_text(json.dumps({'before':engine_before,'after':engine_after,'byte_identical':same,'note':'AA-only optimization is compiled out on arm64; cached measurements reusable only under exact collector keys and verified inventories.'},indent=2)+'\n')
run('five-v3',[sys.executable,root/'benchmarks/generax/fair_compare.py','--suite',root/'benchmarks/generax/fair_suite.json','--aioi',prefix/'bin/aioi','--generax',data/'.bench-deps/GeneRax-2.1.3/build-optimized/bin/generax','--directory',b/'five-v3','--cache',b/'five-cache','--timing-epoch','intel-native-leaf-0.1.12-20261026','--no-import'])
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
extended=load('frozen_aa_collector',old/'support-source/fair_compare.py');extended.ROOT=root
sys.argv=['frozen_aa_collector','--suite',str(root/'benchmarks/results/intel-beagle-push-20261025/five-aa-suite.json'),'--aioi',str(prefix/'bin/aioi'),'--generax',str(data/'.bench-deps/GeneRax-2.1.3/build-optimized/bin/generax'),'--directory',str(b/'five-aa'),'--cache',str(b/'five-aa-cache'),'--timing-epoch','intel-native-leaf-v3-aa-20261026','--no-import'];extended.main()
class JCAdapter:
 def __getattr__(self,name):return getattr(current,name)
 def outputs(self,folder,method,cfg,model='JC'):
  assert model=='JC';return current.outputs(folder,method,cfg)
out=b/'audit';out.mkdir()
for name,path in [('five-standing',b/'five-v3'),('five-aa',b/'five-aa'),('baseline-source',old/'baseline-source')]: (out/name).symlink_to(path,target_is_directory=True)
shutil.copyfile(old/'audit-v4/source-manifest.json',out/'source-manifest.json')
support=root/'benchmarks/performance_round2_20261023/audit.py';text=support.read_text();marker='    for name in ("standing", "aa"):\n';assert text.count(marker)==1;text=text.replace(marker,marker+'        globals()["fair"] = panel_collectors[name]\n');helper=b/'panel_audit.py';helper.write_text(text)
audit=load('native_leaf_panel_audit',helper);audit.ROOT=root;audit.OUT=out;audit.fair=JCAdapter();audit.panel_collectors={'standing':JCAdapter(),'aa':extended};os.environ['AIOI_ROUND2_LOCK_HELD']='1';audit.main()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
(out/'adapter-provenance.json').write_text(json.dumps({'original_audit_sha256':sha(support),'panel_audit_sha256':sha(helper),'adapter_sha256':sha(Path(__file__)),'standing_collector_sha256':sha(root/'benchmarks/generax/fair_compare.py'),'aa_frozen_collector_sha256':sha(old/'support-source/fair_compare.py'),'adaptation':'Choose original collector for each panel; same scientific/RF/pruning/schema/budget/fresh-state checks.'},indent=2)+'\n')
(b/'v3-local-complete.json').write_text(json.dumps({'status':'pass','byte_identical_mac_engine':same,'commands':commands},indent=2)+'\n')
