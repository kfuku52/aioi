"""Serial, rotated before/after/GeneRax comparison with identical time limits."""
import argparse,hashlib,json
from pathlib import Path
from conditions_run import run
from trees import self_test
p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);p.add_argument('--aioi',type=Path,required=True)
p.add_argument('--before',type=Path,required=True);p.add_argument('--generax',type=Path,required=True);p.add_argument('--timeout',type=int,default=60)
o=p.parse_args();base=o.directory.resolve();self_test()
assert all(hashlib.sha256((base/f).read_bytes()).hexdigest()==h for f,h in json.loads((base/'input-sha256.json').read_text()).items())
provenance=json.loads((base/'provenance.json').read_text());assert all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in provenance['executables_and_libraries_sha256'].items())
datasets=json.loads((base/'datasets.json').read_text());rows=[]
for repeat in range(max(d['repetitions'] for d in datasets)):
    for index,d in enumerate(datasets):
        if repeat>=d['repetitions']:continue
        methods=d['methods'];offset=(index+repeat)%len(methods);methods=methods[offset:]+methods[:offset]
        for method in methods:
            binary=o.before if method=='aioi_before' else o.aioi
            rows.append(run(d,method,repeat,base,binary.resolve(),o.generax.resolve(),o.timeout))
            (base/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
print(json.dumps(dict(commands=len(rows),statuses={s:sum(r['status']==s for r in rows) for s in {r['status'] for r in rows}})))
