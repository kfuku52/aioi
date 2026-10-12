"""Fresh fixed-parameter/dense/SciPy/schema replay for improved native outputs."""
import hashlib
import json
import math
import subprocess
from pathlib import Path

import jsonschema
import numpy as np

from conditions_metrics import metrics
from conditions_verify import independent_sequence
from dtlx_generate import dump
from trees import parse

base = Path('benchmarks/results/dtlx-improved-heldout')
rows = json.loads((base / 'results.json').read_text())
schema = json.loads(Path('schemas/run.schema.json').read_text())
executable = Path('install-dtlx-improved/bin/aioi').resolve()
data = {d['id']: d for d in json.loads((base / 'datasets.json').read_text())}
maximum = 0
sequence_maximum = 0
nesting_maximum = 0
checks = []
root_weights = 0
replay = base / 'replay'
for index, row in enumerate(rows):
    if 'metrics' not in row:
        continue
    d = data[row['dataset']]
    record = json.loads((Path(row['output_directory']) / 'aioi.run.json').read_text())
    jsonschema.validate(record, schema)
    assert record['search']['evaluations'] <= 500000
    assert abs(record['scores']['log_parameter_prior'] + row['penalty'] * record['model']['eta']) < 1e-9 if record['model']['eta'] is not None else record['scores']['log_parameter_prior'] == 0
    values = [json.loads(s)['objective'] for s in (Path(row['output_directory']) / 'aioi.search.jsonl').read_text().splitlines()]
    finite = [v for v in values if v is not None]
    assert all(b >= a - 1e-7 for a, b in zip(finite, finite[1:])), (row['dataset'], row['method'], 'trace')
    independent = independent_sequence(record, Path(row['tree_path']))
    seqdelta = abs(independent - record['scores']['log_sequence'])
    assert seqdelta < 1e-7
    sequence_maximum = max(sequence_maximum, seqdelta)
    fresh_metrics = metrics(parse(Path(d['truth']).read_text()), parse(Path(row['tree_path']).read_text()))
    assert fresh_metrics == row['metrics']
    folder = replay / row['dataset'] / row['method']; folder.mkdir(parents=True, exist_ok=True)
    p = record['model']['dtl_parameters']
    rates = folder / 'rates.json'; dump(rates, {k: p[k] for k in ['duplication', 'transfer', 'loss']})
    command = [str(executable), 'evaluate', '--species-tree', str(Path(d['directory']) / 'species.nwk'),
               '--gene-tree', row['tree_path'], '--alignment', d['alignment'],
               '--mapping', str(Path(d['directory']) / 'mapping.tsv'), '--datatype', 'dna', '--model', 'JC',
               '--parameter-mode', 'fixed', '--reconciliation', record['model']['reconciliation'],
               '--dtl-parameters', str(rates), '--root-support', 'off']
    if record['model']['reconciliation'] == 'DTLX':
        command += ['--x-rate', 'fixed:' + format(record['model']['eta'], '.17g'), '--x-penalty', str(row['penalty'])]
    dump(folder / 'command.json', command)
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    fresh = json.loads(result.stdout); dump(folder / 'fixed.json', fresh)
    delta = abs(fresh['scores']['objective_value'] - row['scores']['objective_value'])
    assert delta < 1e-7
    maximum = max(maximum, delta)
    if record['model']['reconciliation'] == 'DTLX':
        command0 = command[:]
        command0[command0.index('--x-rate') + 1] = 'fixed:0'
        command0[command0.index('--x-penalty') + 1] = '0'
        zero = subprocess.run(command0, capture_output=True, text=True)
        assert zero.returncode in [0, 4]
        z = json.loads(zero.stdout)
        commandDTL = command0[:command0.index('--x-rate')]
        commandDTL[commandDTL.index('--reconciliation') + 1] = 'DTL'
        dtl = subprocess.run(commandDTL, capture_output=True, text=True)
        assert dtl.returncode == zero.returncode
        t = json.loads(dtl.stdout)
        if z['scores']['objective_value'] is not None:
            nesting = abs(z['scores']['objective_value'] - t['scores']['objective_value'])
            nesting_maximum = max(nesting_maximum, nesting); assert nesting < 1e-9
        dump(folder / 'eta-zero.json', z); dump(folder / 'DTL.json', t)
        initialization = record['dtlx_initialization']
        if initialization:
            assert record['scores']['objective_value'] >= initialization['boundary_objective'] - 1e-7
            assert initialization['boundary_evaluations'] <= initialization['boundary_evaluation_cap']
    # One root-support replay per independent family checks the opt-in output
    # separately from primary timings, including parameter uncertainty labels.
    if row['method'] == 'X_penalty' and d['start'] == 'NJ' and d['sites'] == 100 and (d['eta_true'] == 0 or d['suite'] != 'X1'):
        command[command.index('--root-support') + 1] = 'conditional'
        supported = subprocess.run(command, capture_output=True, text=True); assert supported.returncode == 0
        support_record = json.loads(supported.stdout); support = support_record['root_support']
        assert not support['parameter_uncertainty_integrated'] and not support['is_bootstrap_support']
        assert len(support['roots']) == 2 * d['genes'] - 3
        assert abs(sum(r['weight'] for r in support['roots']) - 1) < 1e-12
        assert sum(r['returned_root'] for r in support['roots']) == 1
        dump(folder / 'root-support.json', support_record); root_weights += 1
    checks.append(dict(dataset=row['dataset'], method=row['method'], dense_delta=delta, SciPy_delta=seqdelta))
    if index % 50 == 0:
        print('verified', index, flush=True)
provenance = json.loads((base / 'provenance.json').read_text())
source = {name: hashlib.sha256(Path(name).read_bytes()).hexdigest() == digest for name, digest in provenance['source_sha256'].items()}
binaries = {name: hashlib.sha256(Path(name).read_bytes()).hexdigest() == digest for name, digest in provenance['executables_and_libraries_sha256'].items()}
assert all(source.values()) and all(binaries.values())
assert all(hashlib.sha256((base / name).read_bytes()).hexdigest() == digest for name, digest in json.loads((base / 'input-sha256.json').read_text()).items())
dump(base / 'verification.json', dict(status='passed', replays=len(checks), dense_maximum_delta=maximum,
                                     SciPy_maximum_delta=sequence_maximum, eta_zero_nesting_maximum_delta=nesting_maximum,
                                     root_support_families=root_weights, source_unchanged=source,
                                     binaries_unchanged=binaries, checks=checks))
print(json.dumps(dict(status='passed', replays=len(checks), dense_maximum_delta=maximum, SciPy_maximum_delta=sequence_maximum)))
