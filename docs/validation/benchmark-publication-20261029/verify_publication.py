from pathlib import Path
import ast, csv, hashlib, json, re, subprocess
R=Path.cwd();O=R/'benchmarks/results/benchmark-publication-20261029-v028'
pre=json.loads((O/'preflight.json').read_bytes());base=pre['destination_pre_push_sha256']
files=pre['files'];compile_count=0;json_count=0;csv_rows=0
for name in files:
 p=R/name
 if p.suffix=='.py':compile(p.read_bytes(),str(p),'exec');compile_count+=1
 elif p.suffix=='.json':json.loads(p.read_bytes());json_count+=1
 elif p.suffix=='.csv':
  with p.open(newline='')as stream:
   rows=csv.reader(stream);header=next(rows);assert header
   for row in rows:assert len(row)==len(header),(name,len(row),len(header));csv_rows+=1
inventories={}
for folder in ('real-yeast-20261027-v1','real-yeast-diagnosis-20261027-v1'):
 path=R/'docs/validation'/folder/'delivery-sha256.json';rows=json.loads(path.read_bytes())
 for name,sha in rows.items():assert hashlib.sha256((R/name).read_bytes()).hexdigest()==sha,(folder,name)
 inventories[folder]=len(rows)
bundle=R/'aioi_codex_spec_v0.3.0';manifest=json.loads((bundle/'manifest_sha256.json').read_bytes())['files']
for name in ['manifest_sha256.json',*manifest]:assert (bundle/name).read_bytes()==subprocess.check_output(['git','show',base+':aioi_codex_spec_v0.3.0/'+name])
for name,sha in manifest.items():assert hashlib.sha256((bundle/name).read_bytes()).hexdigest()==sha
native_version_only=[]
for name in ['CMakeLists.txt',*subprocess.check_output(['git','ls-files','src','include','cmake','tests','reference','schemas'],text=True).splitlines()]:
 old=subprocess.check_output(['git','show',base+':'+name]);new=(R/name).read_bytes()
 if old!=new:
  normalized=new.replace(b'0.1.28-dev',b'0.1.27-dev').replace(b'project(aioi VERSION 0.1.28 ',b'project(aioi VERSION 0.1.27 ')
  assert normalized==old,name;native_version_only.append(name)
assert len(native_version_only)==8,native_version_only
# An upstream Linux verifier now owns exact environment/fingerprint handling.
assert (R/'benchmarks/generax/event_decision_verify.py').read_bytes()==subprocess.check_output(['git','show',base+':benchmarks/generax/event_decision_verify.py'])
unchanged=[]
for name,row in files.items():
 if name in ('docs/five_method_comparison.md','docs/implementation_status.md','benchmarks/generax/event_decision_verify.py'):continue
 assert hashlib.sha256((R/name).read_bytes()).hexdigest()==row['sha256'],name;unchanged.append(name)
receipt=dict(status='pass',destination='origin/main',pre_push_main=base,version='0.1.28-dev',preserved_original_task_files=len(unchanged),python_sources_compiled=compile_count,json_files_parsed=json_count,csv_rows_checked=csv_rows,delivery_hash_inventories=inventories,original_bundle_files=len(manifest),native_version_only_files=native_version_only,new_inference_change=False,new_timing_measurement=False)
(O/'artifact-check.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
