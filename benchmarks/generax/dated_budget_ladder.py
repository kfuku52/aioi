"""Registered correct-input budget ladder; independent starts and frozen native code."""
import argparse
import collections
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from dated_expanded_common import rf
from dated_expanded_study import METHODS, command as original_command, dump, read
from fair_compare import digest, engine, execute, host, sha
from trees import parse

CAPS = (6000, 20000, 60000)


def command(root, row, binary):
    args, _ = original_command(root, row, row['method'], binary)
    out = root / 'runs' / row['family'] / str(row['cap']) / row['method']
    for flag, value in [('max-evaluations', row['cap'] - 29),
                        ('max-rounds', 200), ('prefix', out / 'result')]:
        args[args.index('--' + flag) + 1] = str(value)
    return args, out


def identity(root, provenance, protocol, args):
    return digest(dict(engine=provenance['engine'], host=provenance['host'],
                       scripts=provenance['scripts'],
                       inputs=sha(root / 'input-sha256.json'), command=args,
                       wall_seconds=protocol['wall_seconds'],
                       protocol=sha(root / 'protocol.json')))


def check_freeze(root, binary):
    v = read(root / 'provenance.json')
    assert engine(binary) == v['engine'] and host() == v['host']
    for name, checksum in {**v['scripts'], **v['native_source']}.items():
        assert sha(name) == checksum, name
    for name, checksum in read(root / 'input-sha256.json').items():
        assert sha(root / name) == checksum, name


def setup(a):
    root, source = a.directory.resolve(), a.source.resolve()
    assert not root.exists(), 'Preserve historical studies; select a new directory'
    old = read(source / 'provenance.json')
    assert engine(a.aioi) == old['engine']
    for name, checksum in old['native_source'].items():
        assert sha(name) == checksum, name
    for name, checksum in read(source / 'input-sha256.json').items():
        assert sha(source / name) == checksum, name
    families = read(source / 'families.json')
    datasets = [d for d in read(source / 'datasets.json') if d['condition'] == 'correct']
    assert len(families) == len(datasets) == 72
    root.mkdir(parents=True)
    protocol = dict(
        suite='dated-budget-ladder-v1', registered_at=time.strftime('%Y-%m-%dT%H:%M:%S%z'),
        source=str(source), source_protocol_sha256=sha(source / 'protocol.json'),
        source_input_manifest_sha256=sha(source / 'input-sha256.json'),
        admission='All 72 existing nonempty families, correct inputs only; no outcome selection',
        independent_families=72, species_counts={'8': 32, '16': 32, '32': 8},
        generating_regimes=['DL', 'DTL', 'DTLX', 'MSC'], inputs=72,
        methods=list(METHODS), counted_caps=list(CAPS), final_diagnostic_reserve=29,
        search_caps=[c - 29 for c in CAPS], scheduled_runs=72 * 9 * 3,
        wall_seconds=300, max_rounds=200, parameter_mode='ml',
        root_search='all', topology_moves='nni', candidate_refinements=4,
        sequence_seed=False, root_eta_profile=False, root_support=False,
        repetitions=1, threads=1,
        order='27 cap/method conditions cyclically rotated by family index; no skipping completed/failed methods',
        starts='Each cap starts independently from the same original input tree; no optimizer resume',
        comparison='Same wall and round ceilings across caps; consumed time/evaluations differ. Fresh 6000-cap measurements; old 20s/40-round study is historical only.',
        completion='success plus no-improving-tested-move is operational termination, not global convergence; DTLX boundary stop and positive-start skip are reported separately',
        numerical_policy='Frozen default max-step .005 plus mandatory configured-half verification; numerical failures retained, no fallback/retry replacement',
        statistics='Family-paired bootstrap 5000 draws seed451, exploratory95% intervals, no multiplicity correction; 32-species n8 separate',
        standing_five='Separate unchanged 20-family/112-input GeneRax DL/DTL + aioi DL/DTL/DTLX suite, exact-key/inventory reuse only',
        timing_limit='One timing repeat; unrelated host jobs/load/temperature not controlled; cyclic order and observed load archived')
    dump(root / 'protocol.json', protocol)
    scripts = [Path(__file__), *[Path(__file__).with_name(x) for x in
               ['dated_expanded_study.py', 'dated_expanded_common.py', 'fair_compare.py', 'trees.py']]]
    v = dict(engine=engine(a.aioi), host=host(), python=sys.executable,
             python_version=sys.version, scripts={str(p.resolve()): sha(p) for p in scripts},
             native_source=old['native_source'])
    dump(root / 'provenance.json', v)
    (root / 'source').mkdir()
    for p in scripts:
        shutil.copy(p, root / 'source' / p.name)
    for d in datasets:
        src = source / d['path']
        dst = root / d['path']
        dst.mkdir(parents=True)
        for name in ['initial.nwk', 'alignment.fa', 'mapping.tsv', 'truth.nwk',
                     'latent.nwk', 'histories.json', 'species-context.json']:
            shutil.copy(src.parent / name, dst.parent / name)
        for name in ['time.nwk', 'substitutions.nwk', 'perturbations.json']:
            shutil.copy(src / name, dst / name)
    dump(root / 'families.json', families)
    dump(root / 'datasets.json', datasets)
    dump(root / 'input-sha256.json', {str(p.relative_to(root)): sha(p)
         for p in sorted((root / 'data').rglob('*')) if p.is_file()})
    order = []
    conditions = [(cap, method) for cap in CAPS for method in METHODS]
    for i, d in enumerate(datasets):
        offset = i % len(conditions)
        for cap, method in conditions[offset:] + conditions[:offset]:
            order.append(dict(d, cap=cap, method=method))
    dump(root / 'execution-plan.json', order)
    check_freeze(root, a.aioi)
    print(json.dumps(dict(registered=protocol['registered_at'], scheduled=len(order))), flush=True)


def run(a):
    root = a.directory.resolve()
    check_freeze(root, a.aioi)
    protocol, v = read(root / 'protocol.json'), read(root / 'provenance.json')
    lock = root / 'writer.lock'
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.write(fd, str(os.getpid()).encode())
    os.close(fd)
    rows = []
    try:
        for d in read(root / 'execution-plan.json'):
            args, out = command(root, d, a.aioi.resolve())
            key = identity(root, v, protocol, args)
            reused = (out / 'measurement.json').exists()
            if reused:
                r = read(out / 'measurement.json')
                assert r['key'] == key
                assert all(sha(out / name) == h for name, h in r['inventory'].items())
            else:
                before = time.strftime('%Y-%m-%dT%H:%M:%S%z')
                load = os.getloadavg()
                r = execute(args, out, time.perf_counter() + protocol['wall_seconds'])
                r.update(key=key, command=args, inventory={str(q.relative_to(out)): sha(q)
                         for q in out.rglob('*') if q.is_file()}, started_at=before,
                         measured_at=time.strftime('%Y-%m-%dT%H:%M:%S%z'),
                         host_loadavg_start=list(load))
                if r['status'] in ('success', 'partial') and not r['finished_before_deadline']:
                    r['status'] = 'late'
                dump(out / 'measurement.json', r)
            row = dict(d, reused=reused, **r, metrics=None, evaluations=None)
            if r['status'] in ('success', 'partial'):
                rec = read(out / 'result.run.json')
                row.update(metrics=rf(parse((root / d['path']).parent.joinpath('truth.nwk').read_text()),
                                      parse(rec['outputs']['gene_tree_newick'])),
                           evaluations=rec['search']['evaluations'] + 1 + rec['parameter_diagnostics']['diagnostic_evaluations'],
                           search_evaluations=rec['search']['evaluations'],
                           diagnostic_evaluations=rec['parameter_diagnostics']['diagnostic_evaluations'],
                           fit_trials=rec['parameter_diagnostics']['trials'],
                           half_step_difference=rec['final_reconciliation_log_difference'],
                           parameters=rec['model']['dtl_parameters'], eta=rec['model']['eta'],
                           stop_reason=rec['search']['stop_reason'], search=rec['search'],
                           objective=rec['scores']['objective_value'],
                           dtlx_initialization=rec['dtlx_initialization'])
                assert row['evaluations'] <= d['cap']
                if d['method'].startswith('dated'):
                    row['time_state_counts'] = rec['numerical_reconciliation']
            elif r['status'] == 'failed':
                errors = (out / 'stderr.log').read_text().splitlines()
                row['error'] = next((x for x in errors if x.startswith('aioi:')),
                                    errors[0] if errors else 'unknown')
            rows.append(row)
            dump(root / 'results.json', rows)
            print(json.dumps(dict(done=len(rows), total=protocol['scheduled_runs'],
                                  family=d['family'], cap=d['cap'], method=d['method'],
                                  status=row['status'], wall=round(row['wall_seconds'], 3),
                                  reused=reused)), flush=True)
        check_freeze(root, a.aioi)
        dump(root / 'completion.json', dict(rows=len(rows),
             statuses=dict(collections.Counter(x['status'] for x in rows)),
             completed_at=time.strftime('%Y-%m-%dT%H:%M:%S%z')))
    finally:
        lock.unlink()


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode', choices=['setup', 'run'])
    p.add_argument('--directory', type=Path, required=True)
    p.add_argument('--source', type=Path, default=Path('benchmarks/results/dated-exposure-expanded-v1'))
    p.add_argument('--aioi', type=Path, required=True)
    a = p.parse_args()
    globals()[a.mode](a)
