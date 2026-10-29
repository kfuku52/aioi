"""Check the corrected shared Newick with the actual GeneRax command."""
import os
from pathlib import Path
import shutil
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
import fair_compare as f
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
base=ROOT/'benchmarks/results/large-runtime-20261027';out=base/'preflight-safe';out.mkdir(exist_ok=False)
cfg=f.read(Path(__file__).with_name('typical_suite.json'));d=f.datasets(cfg)[0]
binary=ROOT/'.bench-deps/GeneRax-2.1.3/build-optimized/bin/generax';inputs=out/'inputs';inputs.mkdir()
(inputs/'mapping.link').write_text(d['mapping_link'])
(inputs/'families.txt').write_text(f.families_text(d,inputs/'mapping.link'))
folder=out/'run';args=f.command(d,'GeneRax_DTL',binary,cfg,folder)
args[args.index('--families')+1]=str(inputs/'families.txt')
result=f.execute(args,folder,time.perf_counter()+60);shutil.copytree(inputs,folder/'input-config')
f.dump(out/'result.json',dict(engine=f.engine(binary),command=args,measurement=result,inventory=f.inventory(folder),scope='Parser/command preflight, excluded from formal timings'))
assert result['status']=='success','Preflight did not complete; inspect the preserved logs'
f.outputs(folder,'GeneRax_DTL',cfg)
print('Corrected GeneRax DTL preflight passed',flush=True)
