#!/usr/bin/env python3
"""Prepare a private review index from the validated clean export."""
import argparse,hashlib,json,os,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--base',required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--directory',type=Path,required=True);o=p.parse_args()
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==o.base
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT),'Preserve other staged changes'
o.directory.mkdir(parents=True,exist_ok=False);env=dict(os.environ,GIT_INDEX_FILE=str((o.directory/'index').resolve()))
def git(*args,**kwargs):return subprocess.check_output(['git',*args],cwd=ROOT,env=env,**kwargs)
def blob(path,data):
 oid=git('hash-object','-w','--stdin',input=data).decode().strip();git('update-index','--add','--cacheinfo','100644,'+oid+','+path)
git('read-tree',o.base)
product=['CMakeLists.txt','README.md','src/search/spr_candidates.cpp','src/search/nni_candidates.cpp','src/search/root_candidates.cpp','src/reconciliation/dl_derivation.cpp','src/reconciliation/history_document.cpp','src/io/validation.cpp','src/cli/analysis.cpp','src/cli/main.cpp','src/search/nni.cpp','src/sequence/likelihood.cpp']
for path in product:blob(path,(o.source/path).read_bytes())
# The performance section is the only addition to pre-existing dirty reports.
begin='<!-- BEGIN TREE SEARCH KERNELS 20261025 -->';end='<!-- END TREE SEARCH KERNELS 20261025 -->'
for path in ['docs/implementation_status.md','docs/five_method_comparison.md']:
 working=(ROOT/path).read_text();original=git('show',o.base+':'+path).decode();assert working.count(begin)==working.count(end)==1
 assert begin not in original;section=working[working.index(begin):working.index(end)+len(end)];title,rest=original.split('\n',1);blob(path,(title+'\n\n'+section+'\n'+rest).encode())
for folder in ['benchmarks/tree_search_kernels_20261025','docs/tree_search_kernels_20261025']:
 for path in sorted((ROOT/folder).rglob('*')):
  if path.is_file() and '__pycache__' not in path.parts and path.suffix!='.pyc':blob(str(path.relative_to(ROOT)),path.read_bytes())
paths=git('diff','--cached','--name-only',text=True).splitlines()
allowed=set(product+['docs/implementation_status.md','docs/five_method_comparison.md'])
assert all(path in allowed or path.startswith(('benchmarks/tree_search_kernels_20261025/','docs/tree_search_kernels_20261025/')) for path in paths)
git('diff','--cached','--check','--','.',':(glob,exclude)**/*.patch')
patch=git('diff','--cached','--binary');(o.directory/'selected.patch').write_bytes(patch);(o.directory/'stat.txt').write_bytes(git('diff','--cached','--stat'))
receipt=dict(base=o.base,tree=git('write-tree',text=True).strip(),paths=paths,patch_sha256=hashlib.sha256(patch).hexdigest(),real_index_unchanged=True)
(o.directory/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT)
print((o.directory/'stat.txt').read_text());print(json.dumps(receipt))
