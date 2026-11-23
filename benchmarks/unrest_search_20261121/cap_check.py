"""Sensitivity: rerun every capped family from its NJ tree, allowing 12 sweeps."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile

from study import HERE,OUT,PREV,ROOT,records,run_arm,sha


def main(build):
    runs=records(OUT/'families.jsonl.gz')+records(OUT/'general-extra.jsonl.gz')
    capped=[r for r in runs if any(v['status']=='partial' for v in r['arms'].values())]
    cases={c['family']:c for c in records(ROOT/'docs/validation/unrest-root-20261120/general.jsonl.gz')}
    params={r['family']:r for r in records(PREV/'fixed-gtr.jsonl.gz')}
    evidence={}
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);source=d/'search.cpp';probe=d/'search'
        original=(HERE/'search.cpp').read_text()
        assert original.count('i<4;')==original.count('capped=i==3;')==1
        source.write_text(original.replace('i<4;','i<12;').replace('capped=i==3;','capped=i==11;'))
        subprocess.run(['c++','-std=c++20','-O3','-DNDEBUG','-I'+str(ROOT/'include'),source,build/'libaioi_core.a',
                        '-Wl,-rpath,'+str(build/'lib'),build/'lib/libhmsbeagle.1.dylib','-o',probe],check=True)
        for row in capped:
            family=row['family']
            case=cases[family];case['truth_T2']=row['truth_T2']
            evidence[family]={}
            for arm in ('late','unrest','cycle'):
                v=run_arm(case,arm,params[family],build/'aioi',probe)
                assert v['status']=='success', v
                old=row['arms'][arm]
                evidence[family][arm]=dict(final=v,original={k:old[k] for k in ('rf','root','T2','moves','sweeps','search_joint')})
        artifact=dict(kind='posthoc_cap_sensitivity',source=sha(source),probe=sha(probe),cap=12,results=evidence)
    (OUT/'cap-check.json').write_text(json.dumps(artifact,indent=2)+'\n')


if __name__=='__main__':main(Path(sys.argv[1]))
