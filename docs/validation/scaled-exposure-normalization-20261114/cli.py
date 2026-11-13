from pathlib import Path
import hashlib
import json
import math
import os
import subprocess
import sys
import time

work, before, after = map(Path, sys.argv[1:])
work.mkdir(parents=True, exist_ok=True)
inputs = {
    "gene.nwk": "((a:.1,c:.1):.1,b:.1);\n",
    "alignment.fa": ">a\nACGTACGC\n>b\nACGTACGT\n>c\nACGTACTT\n",
    "mapping.tsv": "gene\tspecies\na\tA\nb\tB\nc\tC\n",
    "rates.json": '{"duplication":0.025,"transfer":0.02,"loss":0.09}\n',
}
scales = {"normal": 0, "tiny": -1074, "huge": 1020}
for group, exponent in scales.items():
    a, b, internal, c = [repr(math.ldexp(x, exponent)) for x in (4, 8, 1, 12)]
    inputs[f'{group}.nwk'] = f'((A:{a},B:{b}):{internal},C:{c});\n'
inputs.update({'missing.nwk':'((A:1,B):1,C:1);\n', 'zero.nwk':'((A:0,B:0):0,C:0);\n'})
for name, data in inputs.items():
    (work / name).write_text(data)

report = {}
for name in (*scales, 'missing', 'zero'):
    report[name] = {}
    for arm, exe in [('before', before), ('after', after)]:
        prefix = work / f'{name}-{arm}'
        command = [exe, 'evaluate', '--species-tree', work/f'{name}.nwk',
                   '--gene-tree', work/'gene.nwk', '--alignment', work/'alignment.fa',
                   '--mapping', work/'mapping.tsv', '--datatype', 'dna', '--model', 'JC',
                   '--species-units', 'substitutions', '--undated-branch-model', 'scaled',
                   '--parameter-mode', 'fixed', '--reconciliation', 'DTL',
                   '--dtl-parameters', work/'rates.json', '--threads', '1',
                   '--seed', '0', '--prefix', prefix, '--force']
        with Path(str(prefix)+'.log').open('wb') as log:
            start = time.monotonic()
            with subprocess.Popen(command, stdout=log, stderr=log) as child:
                _, status, usage = os.wait4(child.pid, 0)
                child.returncode = os.waitstatus_to_exitcode(status)
            wall = time.monotonic() - start
        record = {'exit': child.returncode, 'wall_seconds': wall,
                  'cpu_seconds': usage.ru_utime + usage.ru_stime,
                  'peak_rss_bytes': usage.ru_maxrss}
        report[name][arm] = record
        if child.returncode == 0:
            result = json.loads(Path(str(prefix)+'.run.json').read_text())
            for key in ('scores', 'species_branch_weights', 'model', 'reconciliation_state_sha256'):
                record[key] = result.get(key)
            for suffix in ('gene_tree.nwk', 'reconciliation.json', 'events.tsv', 'history.nwk'):
                file = Path(str(prefix) + '.' + suffix)
                if file.exists():
                    record[suffix] = hashlib.sha256(file.read_bytes()).hexdigest()
        else:
            record['error'] = Path(str(prefix)+'.log').read_text().strip()

reference = report['normal']['before']
assert reference['exit'] == 0
for group in scales:
    arm = report[group]['after']
    assert arm['exit'] == 0
    assert arm['model'] == reference['model']
    assert arm['gene_tree.nwk'] == reference['gene_tree.nwk']
    assert len(arm['species_branch_weights']) == len(reference['species_branch_weights'])
    assert all(math.isclose(x, y, rel_tol=2e-12, abs_tol=0)
               for x, y in zip(arm['species_branch_weights'], reference['species_branch_weights']))
    for key, value in arm['scores'].items():
        if isinstance(value, (int, float)):
            assert math.isclose(value, reference['scores'][key], rel_tol=0, abs_tol=2e-12)
        else:
            assert value == reference['scores'][key]
for group in ('missing', 'zero'):
    assert report[group]['before']['exit'] == report[group]['after']['exit'] == 2
(work/'cli-results.json').write_text(json.dumps(report, indent=2)+'\n')
for name, pair in report.items():
    print(name, *[(k,v['exit'],v.get('error','')) for k,v in pair.items()])
