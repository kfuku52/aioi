"""Freeze the recorded integrated baseline and build ordinary native variants."""
import argparse,hashlib,io,json,os,shutil,subprocess,tarfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--data-root',type=Path,default=ROOT);p.add_argument('--directory',type=Path,required=True);p.add_argument('--variant',choices=['baseline','release'],required=True);p.add_argument('--baseline-ref',default='ed47ea4f');o=p.parse_args()
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
DATA=o.data_root.resolve();BASE=o.directory.resolve();BASE.mkdir(parents=True,exist_ok=True)
source=ROOT
if o.variant=='baseline':
 source=BASE/'baseline-source';source.mkdir(exist_ok=False)
 revision=subprocess.check_output(['git','rev-parse',o.baseline_ref],cwd=ROOT,text=True).strip()
 with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',revision],cwd=ROOT))) as archive:
  for item in archive:
   if item.isfile():
    path=source/item.name;assert path.resolve().is_relative_to(source.resolve())
    path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(archive.extractfile(item).read());path.chmod(item.mode)
 (BASE/'baseline-commit.txt').write_text(revision+'\n')
OUT=BASE/(o.variant+'-build-record');OUT.mkdir(exist_ok=False);build=BASE/('baseline-build' if o.variant=='baseline' else 'release')
cmake=DATA/'.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake'
if not cmake.is_file():cmake=Path(shutil.which('cmake') or 'cmake')
args=[cmake,'-S',source,'-B',build,'-DCMAKE_BUILD_TYPE=Release','-DBUILD_TESTING=ON','-DAIOI_BUILD_BENCHMARKS=ON','-DAIOI_ENABLE_REFERENCE_TESTS=OFF']
beagle=DATA/'.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412'
if beagle.is_dir():args+=['-DAIOI_BEAGLE_SOURCE_DIR='+str(beagle)]
records=[]
for i,command in enumerate([args,[cmake,'--build',build,'--parallel','2']]):
 command=list(map(str,command))
 with (OUT/(str(i)+'.log')).open('w') as log:r=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
 records.append(dict(command=command,exit_code=r.returncode));(OUT/'commands.json').write_text(json.dumps(records,indent=2)+'\n');r.check_returncode()
if o.variant=='release':
 paths=[ROOT/'CMakeLists.txt',ROOT/'dependencies.lock.json']
 for folder in ['src','include','cmake','tests','schemas']:paths.extend(p for p in (ROOT/folder).rglob('*') if p.is_file())
 (BASE/'final-source.json').write_text(json.dumps({str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},indent=2)+'\n')
