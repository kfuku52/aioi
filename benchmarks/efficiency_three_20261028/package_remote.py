"""Create one compact source/input archive, excluding historical bulk evidence."""
import argparse
import hashlib
import json
import tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;BASE=Path('/opt/benchmark/user/repos/aioi/benchmarks/results/efficiency-three-20261028')
p=argparse.ArgumentParser();p.add_argument('--memory-limit');o=p.parse_args()
protocol=json.loads((BASE/'protocol.json').read_text());cell=dict(protocol['cells'][1])
if o.memory_limit:cell['memory_limit']=o.memory_limit
config=dict(cell=cell,limits=dict(wall_seconds=600,repetitions=1,warmups=0,native_evaluations=1000000000,rounds=100,threads=1,models=['DTL','DTLX']),selection='Smallest registered large-AA cell,64x1000/64species, chosen by size after120s local censoring; all four variants retained. Separate Linux/Xeon follow-up, not pooled with Mac timings.',persistent_storage='One source tar, one binary tar, compressed result tars and scheduler logs only. All unpack/build objects use scheduler TMPDIR and are removed in finally.')
(BASE/'remote-protocol.json').write_text(json.dumps(config,indent=2)+'\n')
(HERE/'remote-protocol.json').write_text(json.dumps(config,indent=2)+'\n')
inventory={}
with tarfile.open(BASE/'source.tar.gz','w:gz') as archive:
    for variant,source in [('baseline',BASE/'baseline-source'),('experimental',BASE/'adaptive-v2-source')]:
        for path in sorted(source.rglob('*')):
            if not path.is_file():continue
            relative=path.relative_to(source);parts=relative.parts
            if parts[0] in ['.agents','.github','aioi_codex_spec_v0.3.0']:continue
            if parts[0]=='docs' and (len(parts)<2 or parts[1]!='dependencies'):continue
            if parts[0]=='benchmarks' and path.suffix not in ['.cpp','.hpp','.h']:continue
            name=str(Path(variant)/relative);archive.add(path,arcname=name,recursive=False);inventory[name]=hashlib.sha256(path.read_bytes()).hexdigest()
    beagle=Path('/opt/benchmark/user/repos/aioi/.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412')
    for path in sorted(beagle.rglob('*')):
        if not path.is_file() or any(p in ['.git','__pycache__'] for p in path.relative_to(beagle).parts):continue
        name=str(Path('beagle')/path.relative_to(beagle));archive.add(path,arcname=name,recursive=False);inventory[name]=hashlib.sha256(path.read_bytes()).hexdigest()
    for path in [HERE/'remote.py',BASE/'remote-protocol.json']:
        archive.add(path,arcname=path.name);inventory[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
    for path in cell['paths'].values():
        path=Path(path);archive.add(path,arcname='inputs/'+path.name);inventory['inputs/'+path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
record=dict(files=len(inventory),bytes=(BASE/'source.tar.gz').stat().st_size,sha256=hashlib.sha256((BASE/'source.tar.gz').read_bytes()).hexdigest(),inventory=inventory)
(BASE/'remote-transport.json').write_text(json.dumps(record,indent=2)+'\n');print({k:v for k,v in record.items() if k!='inventory'})
