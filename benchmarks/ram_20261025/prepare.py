#!/usr/bin/env python3
"""Prepare a fresh reproduction; never overwrite any historical study output."""
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

ROOT=Path(__file__).resolve().parents[2]
SHARED=Path('/opt/benchmark/user/repos/aioi')
BASE='3d825c9b5753b2a47c93d69879f5966c7b5d1ee8'
OUT=ROOT/'benchmarks/results/ram-20261025-main-0.1.8'
BEFORE=ROOT/'benchmarks/results/ram-20261025-main-0.1.8-source-before'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    assert sys.version_info>=(3,12),'Use the recorded development Python3.14 interpreter'
    assert not OUT.exists() and not BEFORE.exists(),'Use a fresh checkout; preserve all prior runs'
    for name in ('inside-reuse-heldout','generax-ml-heldout'):
        assert not (ROOT/'benchmarks/results'/name).exists(),'Preserve existing input copies'
    OUT.mkdir(parents=True);BEFORE.mkdir()
    archive=subprocess.check_output(['git','archive','--format=tar',BASE],cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(archive)) as source:source.extractall(BEFORE,filter='data')
    for name in ('inside-reuse-heldout','generax-ml-heldout'):
        source=SHARED/'benchmarks/results'/name;target=ROOT/'benchmarks/results'/name
        manifest=json.loads((source/'input-sha256.json').read_text())
        for relative in ('datasets.json','input-sha256.json',*manifest):
            path=Path(relative);assert not path.is_absolute() and '..' not in path.parts
            destination=target/path;destination.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(source/path,destination)
            assert sha(source/path)==sha(destination)
            if relative in manifest:assert sha(destination)==manifest[relative]
    paths=['CMakeLists.txt',*map(str,(ROOT/'src').rglob('*.cpp')),
           *map(str,(ROOT/'include').rglob('*.hpp')),*map(str,(ROOT/'tests').rglob('*'))]
    frozen={str(Path(p).relative_to(ROOT) if Path(p).is_absolute() else p):sha(ROOT/p)
            for p in paths if (ROOT/p).is_file()}
    evidence=ROOT/'docs/ram_20261025/evidence.json'
    if evidence.exists():assert frozen==json.loads(evidence.read_text())['source_manifest'],'Use the recorded published source'
    (OUT/'candidate-v2-source-manifest.json').write_text(json.dumps(frozen,indent=2)+'\n')
    print('Prepared immutable baseline archive, verified standing inputs and candidate manifest')
if __name__=='__main__':main()
