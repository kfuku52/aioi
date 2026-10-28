"""Recover exact recorded harness epochs from the small reviewed edits."""
import hashlib
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent;BASE=Path('/opt/benchmark/user/repos/aioi/benchmarks/results/efficiency-three-20261028')
folder=BASE/'helper-source';folder.mkdir(exist_ok=True)
current=(HERE/'measure.py').read_text();versions={'current':current}
old=current.replace("'complete','legacy-aa','dna50','scale'","'complete','legacy-aa','scale'")
start=old.index("    if o.panel=='dna50':")
end=old.index("    elif o.panel=='legacy-aa':",start)
old=old[:start]+"    if o.panel=='legacy-aa':"+old[end+len("    elif o.panel=='legacy-aa':"):]
old=old.replace("        datatype,model=('dna','JC') if o.panel=='dna50' else ('aa','LG+G4+I')\n",'')
old=old.replace("'--datatype',datatype,'--model',model","'--datatype','aa','--model','LG+G4+I'")
old=old.replace("'40' if fixed else '1000000000' if o.panel=='dna50' else '500000'","'40' if fixed else '500000'")
versions['legacy-added']=old
old=old.replace("'complete','legacy-aa','scale'","'complete','scale'")
start=old.index("    if o.panel=='legacy-aa':")
end=old.index("    elif o.panel=='complete':",start)
old=old[:start]+"    if o.panel=='complete':"+old[end+len("    elif o.panel=='complete':"):]
old=old.replace('experiment=protocol,selected_cells=cells,panel=','experiment=protocol,panel=')
versions['path-fixed']=old
pilot=old.replace("    engine_paths=f.read(OUT/'engine-paths.json') if (OUT/'engine-paths.json').exists() else {v:str(OUT/'build-'/v/'aioi') for v in o.variants}\n",'')
pilot=pilot.replace("engines={v:f.engine(Path(engine_paths[v])) for v in o.variants}","engines={v:f.engine(OUT/'build-'/v/'aioi') for v in o.variants}")
pilot=pilot.replace("assert engines=={v:f.engine(Path(engine_paths[v])) for v in o.variants}","assert engines=={v:f.engine(OUT/'build-'/v/'aioi') for v in o.variants}")
versions['pilot']=pilot
found={}
for name,text in versions.items():
    digest=hashlib.sha256(text.encode()).hexdigest();(folder/(digest+'.py')).write_text(text);found[digest]=name
records=[]
for path in sorted([*BASE.glob('timing-*/protocol.json'),*BASE.glob('profile-*/protocol.json')]):
    doc=json.loads(path.read_text());digest=doc['measurement_script_sha256'];records.append(dict(panel=path.parent.name,sha256=digest,recovered_epoch=found.get(digest)))
(BASE/'helper-source-recovery.json').write_text(json.dumps(records,indent=2)+'\n')
print(json.dumps(records,indent=2));assert all(r['recovered_epoch'] for r in records),'Inspect an unpreserved harness edit before making a reproducibility claim'
