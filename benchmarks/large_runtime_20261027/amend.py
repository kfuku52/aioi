"""Preserve pilot files and prepare semantically identical safe-label inputs."""
import os
from pathlib import Path
import re
import shutil
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
import fair_compare as f
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
base=ROOT/'benchmarks/results/large-runtime-20261027'
old=base/'source';new=base/'source-safe';shutil.copytree(old,new)
data=f.read(old/'datasets.json');hashes={}
for row in data:
    folder=new/'data'/row['id']
    for name in ['species.nwk','gene.nwk','initial.nwk','truth.nwk']:
        p=folder/name;before=p.read_text();after=re.sub(r"'([Sg][0-9]+)'",r'\1',before)
        assert "'" not in after and f.parse(before)==f.parse(after),'Tree semantics changed'
        p.write_text(after)
    row.update(directory=str(folder),initial=str(folder/'initial.nwk'),truth=str(folder/'truth.nwk'),alignment=str(folder/'alignment.fasta'))
    for p in folder.iterdir():
        if p.is_file():hashes[str(p.relative_to(new))]=f.sha(p)
f.dump(new/'datasets.json',data);f.dump(new/'input-sha256.json',hashes)
for name in ['typical','scale']:
    p=Path(__file__).with_name(name+'_suite.json');cfg=f.read(p)
    cfg['sources'][0]['directory']=str(new.relative_to(ROOT));cfg['aioi_total_cap']=1000000000
    cfg['timing_epoch']='large-runtime-20261027-safe-wall-'+name
    cfg['description']+=' Corrected common safe-label Newick, identical parsed trees; nonbinding1e9 native trial ceiling to measure completion under60s rather than the pilot500000-trial prefix.'
    f.dump(p,cfg)
f.dump(base/'amendment-safe-wall.json',dict(reason='GeneRax rejects quoted labels; remove safe label quotes in common input to all methods, asserting parsed tree equality. Pilot native large cases reached500000 evaluations, so use1e9 on every corrected size to prioritize completion under the shared60s wall budget.',
    preserved=['source','typical','scale','cache'],new_source=str(new),same_cases=True,all_five_methods=True,
    aioi_total_cap=1000000000,wall_seconds=60,no_pilot_timing_reuse=True,script_sha256=f.sha(Path(__file__))))
