"""Serial, resumable native comparison; every method has the same per-input cap."""
import hashlib
import json
import os
import re
import signal
import subprocess
import time
from pathlib import Path

from conditions_metrics import metrics
from dtlx_generate import dump
from trees import parse


def run(dataset, method, configuration, base, timeout=60, cap=500000):
    folder = base / 'runs' / dataset['id'] / method
    if (folder / 'result.json').exists():
        return json.loads((folder / 'result.json').read_text())
    assert not folder.exists(), f'Inspect incomplete execution before resuming: {folder}'
    folder.mkdir(parents=True)
    executable = Path(configuration['executable']).resolve()
    inputs = Path(dataset['directory'])
    command = [str(executable), 'infer', '--species-tree', str(inputs / 'species.nwk'),
               '--gene-tree', dataset['initial'], '--alignment', dataset['alignment'],
               '--mapping', str(inputs / 'mapping.tsv'), '--datatype', 'dna', '--model', 'JC',
               '--parameter-mode', 'ml', '--reconciliation', configuration['model'],
               '--dtl-mode', 'undated', '--species-units', 'topology', '--origin', 'uniform',
               '--ascertainment', 'at-least-one', '--root-search', 'all',
               '--topology-moves', 'spr', '--spr-radius', '5', '--candidate-refinements', '24',
               '--max-evaluations', str(cap), '--max-rounds', '100', '--threads', '1',
               '--seed', '0', '--prefix', str(folder / 'aioi')]
    if configuration['model'] == 'DTLX':
        command += ['--x-rate', 'auto']
    command += configuration.get('arguments', [])
    environment = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1',
                       VECLIB_MAXIMUM_THREADS='1')
    dump(folder / 'command.json', dict(argv=command, evaluation_cap=cap, wall_cap=timeout,
                                      training_penalty=configuration.get('penalty', 0)))
    started = time.perf_counter()
    expired = False
    with (folder / 'stdout.log').open('w') as stdout, (folder / 'stderr.log').open('w') as stderr:
        process = subprocess.Popen(['/usr/bin/time', '-l'] + command, stdout=stdout,
                                   stderr=stderr, env=environment, start_new_session=True)
        try:
            code = process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            expired = True
            os.killpg(process.pid, signal.SIGKILL)
            code = process.wait()
    elapsed = time.perf_counter() - started
    memory = re.search(r'(\d+)\s+maximum resident set size', (folder / 'stderr.log').read_text())
    row = dict(dataset=dataset['id'], family=dataset['family'], suite=dataset['suite'],
               condition=dataset['condition'], sites=dataset['sites'], start=dataset['start'],
               stratum=dataset.get('stratum', dataset['condition']),
               eta_true=dataset.get('eta_true'), species=dataset['species'], genes=dataset['genes'],
               method=method, status='timeout' if expired else 'success' if code == 0 else
               'partial' if code == 6 else 'failed', exit_code=code, wall_seconds=elapsed,
               peak_rss_bytes=int(memory.group(1)) if memory else None,
               binary_sha256=hashlib.sha256(executable.read_bytes()).hexdigest(),
               output_directory=str(folder), penalty=configuration.get('penalty', 0))
    if code in [0, 6]:
        record = json.loads((folder / 'aioi.run.json').read_text())
        tree = folder / 'aioi.gene_tree.nwk'
        row.update(tree_path=str(tree), metrics=metrics(parse(Path(dataset['truth']).read_text()),
                                                       parse(tree.read_text())),
                   scores=record['scores'], estimated_model=record['model'], search=record['search'],
                   dtlx_initialization=record.get('dtlx_initialization'),
                   seed_diagnostics=record.get('seed_diagnostics'))
    dump(folder / 'result.json', row)
    print(json.dumps({k: row[k] for k in ['dataset', 'method', 'status', 'wall_seconds']}), flush=True)
    return row


def execute(base, configurations):
    hashes = json.loads((base / 'input-sha256.json').read_text())
    assert all(hashlib.sha256((base / name).read_bytes()).hexdigest() == digest
               for name, digest in hashes.items())
    rows = []
    for index, dataset in enumerate(json.loads((base / 'datasets.json').read_text())):
        methods = list(configurations)
        offset = index % len(methods)
        for method in methods[offset:] + methods[:offset]:
            rows.append(run(dataset, method, configurations[method], base))
            dump(base / 'results.json', rows)
    return rows


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--directory', type=Path, required=True)
    options = parser.parse_args()
    base = options.directory.resolve()
    configurations = json.loads((base / 'methods.json').read_text())
    freeze = json.loads((base / 'provenance.json').read_text())
    assert all(hashlib.sha256(Path(name).read_bytes()).hexdigest() == digest
               for name, digest in freeze['executables_and_libraries_sha256'].items())
    execute(base, configurations)
