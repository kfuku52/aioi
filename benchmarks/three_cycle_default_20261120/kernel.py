"""Compile comparable clients for the native and archived three-cycle scorers."""
import argparse
import gzip
import json
from pathlib import Path
from statistics import median
import subprocess
from tempfile import TemporaryDirectory

from replay import HERE, OUT, PANEL, ROOT, inputs, sha
from confirm import measure


def main():
    parser = argparse.ArgumentParser()
    for k in ('old_build','new_build','prototype_obj'):
        parser.add_argument(k, type=Path)
    args = parser.parse_args()
    reference = {r['family']:r['methods']['aioi_DTLX']['tree']
                 for r in map(json.loads,gzip.open(PANEL/'cycles-results.jsonl.gz','rt'))}
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        clients = {}
        for arm,build in [('old',args.old_build),('new',args.new_build)]:
            clients[arm]=work/arm
            extra=['-DAIOI_FROZEN_THREE_CYCLE_PROTOTYPE',str(HERE.parent/'replacement_cycles_20261120/three_cycles.cpp'),
                   str(args.prototype_obj)] if arm=='old' else []
            subprocess.run(['c++','-std=c++20','-O3','-I'+str(ROOT/'include'),str(HERE/'kernel.cpp'),
                            *extra,str(build/'libaioi_core.a'),'-L'+str(build/'lib'),'-lhmsbeagle',
                            '-Wl,-rpath,'+str(build/'lib'),'-o',str(clients[arm])],check=True)
        rows=[]
        for i,c in enumerate(map(json.loads,gzip.open(PANEL/'cycles.jsonl.gz','rt'))):
            if i==24: break
            paths=inputs(work,c)
            (work/'tree').write_text(reference[c['family']])
            row={'family':c['family']}
            scores={}
            for arm in (('new','old') if i%2 else ('old','new')):
                row[arm]=measure([str(clients[arm]),str(work/'tree'),paths['alignment']],work/'stdout',work/'err')
                kernel,*scores[arm]=map(float,(work/'stdout').read_text().split())
                row[arm]['warm_kernel_wall']=kernel
            row['max_error']=max(abs(a-b) for a,b in zip(scores['old'],scores['new'],strict=True))
            assert row['max_error']<1e-7
            rows.append(row)
        report=dict(rows=rows, repeats=7, cold_calls=1, warmup_timed=False,
                    libraries={arm:sha(p/'libaioi_core.a') for arm,p in [('old',args.old_build),('new',args.new_build)]},
                    prototype_object=sha(args.prototype_obj), client=sha(HERE/'kernel.cpp'),
                    medians={arm:{k:median(r[arm][k] for r in rows) for k in rows[0][arm]} for arm in clients},
                    paired_median_ratio={k:median(r['new'][k]/r['old'][k] for r in rows) for k in rows[0]['old']},
                    max_error=max(r['max_error'] for r in rows))
        (OUT/'kernel.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__ == '__main__':
    main()
