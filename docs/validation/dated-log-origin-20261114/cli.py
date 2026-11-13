import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

work, before, after = map(Path, sys.argv[1:])
work.mkdir(parents=True, exist_ok=True)
cases = (
    ("development", "(A:1,B:1);", "(a:.1,b:.1);", "AB", 5e-324, 1., 2.),
    ("independent", "((A:.5,B:.5):1.5,(C:1,D:1):1);",
     "((a:.2,b:.1):.3,(c:.1,d:.2):.1);", "ABCD", 2e-323, .6, 5.5),
)
results = {}
for case, species, genes, names, stem, rho, volume in cases:
    path = work / case
    path.mkdir(exist_ok=True)
    tips = names.lower()
    inputs = {
        "species.nwk": species + "\n",
        "genes.nwk": genes + "\n",
        "alignment.fa": ''.join(f'>{tip}\n{seq}\n' for tip, seq in zip(
            tips, ('ACGTACGC','ACGTACGT','ACGTGCGC','ACGTTCGT'), strict=False)),
        "mapping.tsv": 'gene\tspecies\n' + ''.join(f'{tip}\t{sp}\n' for tip, sp in zip(tips, names)),
        "rates.json": '{"duplication":0,"transfer":0,"loss":0}\n',
    }
    for name, contents in inputs.items():
        (path / name).write_text(contents)
    for origin in ("uniform", "crown"):
        arms = {}
        results[f'{case}:{origin}'] = arms
        for arm, exe in (('before', before), ('after', after)):
            prefix = path / f'{arm}-{origin}'
            command = [
                exe, 'evaluate', '--species-tree', path/'species.nwk',
                '--gene-tree', path/'genes.nwk', '--alignment', path/'alignment.fa',
                '--mapping', path/'mapping.tsv', '--datatype', 'dna', '--model', 'JC',
                '--species-units', 'time', '--origin', origin, '--stem-length', str(stem),
                '--default-detection', str(rho), '--parameter-mode', 'fixed',
                '--ascertainment', 'none', '--reconciliation', 'DTL', '--dtl-parameters',
                path/'rates.json', '--threads', '1', '--seed', '0', '--prefix', prefix, '--force',
            ]
            with (path/f'{arm}-{origin}.log').open('wb') as log:
                start = time.monotonic()
                with subprocess.Popen(command, stdout=log, stderr=log) as child:
                    _, status, usage = os.wait4(child.pid, 0)
                    child.returncode = os.waitstatus_to_exitcode(status)
                elapsed = time.monotonic() - start
            run = json.loads(Path(str(prefix)+'.run.json').read_text())
            tree = Path(str(prefix)+'.gene_tree.nwk')
            arms[arm] = {
                'exit': child.returncode, 'status': run['status'], 'scores': run['scores'],
                'epochs': run['numerical_reconciliation']['epochs'],
                'time_metadata': run['time_metadata'],
                'wall_seconds': elapsed, 'cpu_seconds': usage.ru_utime+usage.ru_stime,
                'peak_rss_bytes': usage.ru_maxrss,
                'gene_tree_sha256': hashlib.sha256(tree.read_bytes()).hexdigest() if tree.exists() else None,
            }
        expected = len(names)*math.log(rho)
        if origin == 'uniform':
            expected += math.log(stem) - math.log(volume+stem)
        # The metadata reports branch durations in the solver's normalized scale.
        assert arms['after']['status'] == 'success', arms
        assert math.isclose(arms['after']['scores']['log_reconciliation'], expected, rel_tol=0, abs_tol=2e-12)
        assert arms['after']['epochs'][-1]['duration_internal'] == stem / arms['after']['time_metadata']['original_units_per_internal_unit']
        if origin == "crown": assert arms["before"]["scores"] == arms["after"]["scores"]
        results[f'{case}:{origin}']['analytic_log_reconciliation'] = expected

(work/'cli-results.json').write_text(json.dumps(results, indent=2)+'\n')
print({case: [row['before']['exit'],row['after']['exit']] for case,row in results.items()})
