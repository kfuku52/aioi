"""Frozen four/eight-tip search comparison; experimental known-MSC prior only.

Commands: setup, run, analyze, verify. All study paths are repository-relative.
Python/msprime are development dependencies, never installed aioi dependencies.
"""
import argparse
import hashlib
import json
import math
import os
import platform
import random
import re
import signal
import subprocess
import time
from collections import Counter
from pathlib import Path

from trees import metrics, nj_start, parse, summary, self_test

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'benchmarks/results/msc-search-study'
EXE = ROOT / 'build/aioi_msc_search'
METHODS = ['sequence', 'max', 'sum']


def dump(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')
    temporary.replace(path)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes():
    files = [ROOT / 'CMakeLists.txt', Path(__file__), ROOT / 'benchmarks/generax/trees.py',
             ROOT / 'benchmarks/msc_reference.cpp', ROOT / 'benchmarks/msc_search.cpp']
    files += [p for folder in ['src', 'include', 'cmake'] for p in (ROOT / folder).rglob('*') if p.is_file()]
    return {str(p.relative_to(ROOT)): sha(p) for p in sorted(files)}


def executable_hashes():
    return {str(p.relative_to(ROOT)): sha(p) for p in [EXE, ROOT / 'build/lib/libhmsbeagle.1.dylib',
                                                     ROOT / 'build/lib/libhmsbeagle-cpu.41.so']}


def check_frozen():
    protocol = json.loads((BASE / 'protocol.json').read_text())
    for label in ['source_sha256', 'executable_sha256']:
        for name, digest in protocol[label].items():
            assert sha(ROOT / name) == digest, f'Frozen file changed: {name}'
    for name, digest in json.loads((BASE / 'input-sha256.json').read_text()).items():
        assert sha(BASE / name) == digest, f'Study input changed: {name}'
    return protocol


def species_tree(labels, interval, shape):
    def build(names):
        if len(names) == 1:
            return names[0], 0., []
        split = len(names) // 2 if shape == 'balanced' else len(names) - 1
        children = [build(names[:split]), build(names[split:])]
        height = .1 if len(names) == 2 else max(c[1] for c in children) + interval
        return '', height, children
    def emit(node, parent=None):
        label, height, children = node
        text = label if not children else '(' + ','.join(emit(c, height) for c in children) + ')'
        return text + (';' if parent is None else ':' + format(parent - height, '.17g'))
    return emit(build(labels))


def random_start(labels, seed):
    rng = random.Random(seed)
    active = list(sorted(labels))
    while len(active) > 1:
        a = active.pop(rng.randrange(len(active)))
        b = active.pop(rng.randrange(len(active)))
        active.append(f'({a}:0.1,{b}:0.1)')
    return active[0] + ';\n'


def sequences(tree, sites, rng):
    import numpy as np
    nodes, root = parse(tree)
    output = {}
    def visit(i, state):
        if i != root:
            retain = rng.random(sites) < math.exp(-4 * nodes[i]['length'] / 3)
            state = np.where(retain, state, rng.integers(4, size=sites))
        if not nodes[i]['children']:
            output[nodes[i]['label']] = ''.join(np.array(list('ACGT'))[state])
        for c in nodes[i]['children']:
            visit(c, state)
    visit(root, rng.integers(4, size=sites))
    return output


def setup():
    import msprime
    import numpy as np
    assert not BASE.exists(), 'Preserve existing study; choose another study directory.'
    self_test()
    BASE.mkdir(parents=True)
    protocol = dict(seed=2026101201, species=[4, 8], shapes=['balanced', 'ladder'],
        internal_intervals=[.05, .5, 2.], independent_families_per_stratum=2,
        total_independent_families=24, sites=[100, 500], starts=['NJ', 'random'],
        methods=METHODS, inference_caps=dict(evaluations=200000, seconds=10, rounds=100, threads=1),
        search='Identical branch passes, radius-5 SPR, top-8 joint plus top-4 sequence shortlist; serial rotated method order.',
        root_reporting='MSC emits its maximum-probability root even for the sum objective. Sequence root is arbitrary and excluded from root accuracy.',
        primary='Unrooted normalized RF, paired by independent genealogy; average the two starts within family/site.',
        secondary=['root accuracy for MSC only', 'wall seconds', 'peak RSS', 'partial and failed counts', 'NJ/random sensitivity'],
        uncertainty='10000 paired bootstrap draws over 12 independent genealogies per size; stratified by shape/interval. Exploratory small study.',
        sequence_scale=.1, coalescent_population_size=1, ploidy=1,
        true_DTL=dict(D=0, T=0, L=0), no_selection_on_realized_discordance=True,
        known_MSC_parameters=True, gene_times_integrated_with_sequence=False,
        product_MSC_implemented=False, no_general_superiority_claim=True,
        msprime_version=msprime.__version__, numpy_version=np.__version__, python_version=platform.python_version(),
        machine=platform.machine(), platform=platform.platform(),
        source_sha256=source_hashes(), executable_sha256=executable_hashes())
    # Freeze configuration and implementation before drawing any study genealogy.
    dump(BASE / 'protocol.json', protocol)
    datasets = []
    for n in protocol['species']:
        labels = list('ABCDEFGH'[:n])
        for shape in protocol['shapes']:
            for interval in protocol['internal_intervals']:
                species = species_tree(labels, interval, shape)
                demography = msprime.Demography.from_species_tree(species, initial_size=1,
                    generation_time=1, time_units='yr')
                for replicate in range(protocol['independent_families_per_stratum']):
                    index = len(datasets) // 4
                    seed = protocol['seed'] + index * 1000
                    family = f'msc{n}-{shape}-t{interval}-{replicate}'
                    folder = BASE / 'data' / family
                    folder.mkdir(parents=True)
                    genealogy = msprime.sim_ancestry(samples={s: 1 for s in labels},
                        demography=demography, ploidy=1, recombination_rate=0,
                        sequence_length=1, random_seed=seed)
                    leaf_labels = {u: genealogy.population(genealogy.node(u).population).metadata['name'].lower()
                                   for u in genealogy.samples()}
                    truth = genealogy.first().as_newick(node_labels=leaf_labels)
                    nodes, root = parse(truth)
                    def emit(i):
                        text = nodes[i]['label'] if not nodes[i]['children'] else '(' + ','.join(emit(c) for c in nodes[i]['children']) + ')'
                        return text + (';' if i == root else ':' + format(nodes[i]['length'] * .1, '.17g'))
                    truth = emit(root)
                    (folder / 'species.nwk').write_text(species + '\n')
                    (folder / 'mapping.tsv').write_text('gene\tspecies\n' + ''.join(f'{s.lower()}\t{s}\n' for s in labels))
                    (folder / 'truth.nwk').write_text(truth + '\n')
                    genealogy.dump(str(folder / 'ancestry.trees'))
                    dump(folder / 'history.json', dict(seed=seed, species=n, shape=shape,
                        interval=interval, selection='none', population_size=1, ploidy=1, D=0, T=0, L=0))
                    dna = sequences(truth, 500, np.random.default_rng(seed + 500))
                    for sites in protocol['sites']:
                        short = {g: s[:sites] for g, s in dna.items()}
                        (folder / f'n{sites}.fasta').write_text(''.join(f'>{g}\n{s}\n' for g, s in sorted(short.items())))
                        for start in protocol['starts']:
                            initial = nj_start(short, seed + sites) if start == 'NJ' else random_start(short, seed + 555)
                            (folder / f'n{sites}.{start}.nwk').write_text(initial)
                            datasets.append(dict(id=f'{family}-n{sites}-{start}', family=family,
                                species=n, shape=shape, interval=interval, stratum=f'{shape}-t{interval}',
                                sites=sites, start=start, directory=str(folder.relative_to(ROOT))))
    dump(BASE / 'datasets.json', datasets)
    dump(BASE / 'input-sha256.json', {str(p.relative_to(BASE)): sha(p) for p in sorted(BASE.rglob('*')) if p.is_file()})
    print(f'Frozen {len(datasets)} inputs / 24 independent genealogies / {len(datasets) * len(METHODS)} executions', flush=True)


def run():
    protocol = check_frozen()
    cap = protocol['inference_caps']
    rows = []
    environment = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1')
    for index, d in enumerate(json.loads((BASE / 'datasets.json').read_text())):
        order = METHODS[index % 3:] + METHODS[:index % 3]
        for method in order:
            folder = BASE / 'runs' / d['id'] / method
            if (folder / 'result.json').exists():
                rows.append(json.loads((folder / 'result.json').read_text()))
                continue
            assert not folder.exists(), f'Inspect incomplete execution before resuming: {folder}'
            folder.mkdir(parents=True)
            data = ROOT / d['directory']
            command = [str(EXE), 'infer', str(data / 'species.nwk'), str(data / 'mapping.tsv'),
                str(data / f'n{d["sites"]}.fasta'), str(data / f'n{d["sites"]}.{d["start"]}.nwk'),
                'coalescent', method, str(folder / 'msc'), str(cap['evaluations']), str(cap['seconds'])]
            dump(folder / 'command.json', dict(argv=command))
            started = time.perf_counter()
            with (folder / 'stdout.log').open('w') as out, (folder / 'stderr.log').open('w') as err:
                try:
                    process = subprocess.Popen(['/usr/bin/time', '-l'] + command, stdout=out, stderr=err,
                        env=environment, start_new_session=True)
                    code = process.wait(timeout=cap['seconds'] + 20)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
                    code = -9
            elapsed = time.perf_counter() - started
            memory = re.search(r'(\d+)\s+maximum resident set size', (folder / 'stderr.log').read_text())
            row = dict(**d, method=method, exit_code=code,
                status='success' if code == 0 else 'partial' if code == 6 else 'timeout' if code == -9 else 'failed',
                wall_seconds=elapsed, peak_rss_bytes=int(memory.group(1)) if memory else None)
            if code in [0, 6]:
                record = json.loads((folder / 'msc.run.json').read_text())
                tree = (folder / 'msc.gene_tree.nwk').read_text()
                row.update(record=record, tree=tree, metrics=metrics(parse((data / 'truth.nwk').read_text()), parse(tree)))
                if method == 'sequence':
                    for key in ['root_correct', 'rooted_rf', 'rooted_rf_normalized', 'rooted_tree_exact']:
                        row['metrics'][key] = None
            dump(folder / 'result.json', row)
            rows.append(row)
            dump(BASE / 'results.json', rows)
        print(f'Completed {index + 1}/96 inputs: {d["id"]}', flush=True)
    dump(BASE / 'results.json', rows)


def analyze():
    import numpy as np
    check_frozen()
    rows = json.loads((BASE / 'results.json').read_text())
    assert len(rows) == 288 and len({(r['id'], r['method']) for r in rows}) == 288
    results = {}
    for n in [4, 8]:
        for sites in [100, 500]:
            group = [r for r in rows if r['species'] == n and r['sites'] == sites]
            methods = {}
            for method in METHODS:
                subset = [r for r in group if r['method'] == method]
                valid = [r for r in subset if 'metrics' in r]
                methods[method] = dict(inputs=len(subset), valid=len(valid), status=dict(Counter(r['status'] for r in subset)),
                    RF=float(np.mean([r['metrics']['unrooted_rf_normalized'] for r in valid])) if valid else None,
                    mean_seconds=float(np.mean([r['wall_seconds'] for r in subset])),
                    median_seconds=float(np.median([r['wall_seconds'] for r in subset])),
                    maximum_rss_bytes=max((r['peak_rss_bytes'] or 0) for r in subset),
                    exact=sum(r['metrics']['topology_exact'] for r in valid),
                    root_correct=sum(r['metrics']['root_correct'] for r in valid) if method != 'sequence' else None,
                    RF_by_start={start: float(np.mean([r['metrics']['unrooted_rf_normalized'] for r in valid if r['start'] == start]))
                                 for start in ['NJ', 'random']})
            pairs = {}
            for a, b in [('sum', 'max'), ('sum', 'sequence'), ('max', 'sequence')]:
                family_delta = []
                for family in sorted({r['family'] for r in group}):
                    by_method = {method: {r['start']: r for r in group if r['family'] == family and r['method'] == method and 'metrics' in r}
                                 for method in [a, b]}
                    common = sorted(by_method[a].keys() & by_method[b].keys())
                    if len(common) != 2:
                        continue
                    delta = np.mean([by_method[a][s]['metrics']['unrooted_rf_normalized'] - by_method[b][s]['metrics']['unrooted_rf_normalized'] for s in common])
                    family_delta.append(dict(family=family, stratum=by_method[a][common[0]]['stratum'], delta=float(delta)))
                strata = sorted({r['stratum'] for r in family_delta})
                rng = np.random.default_rng(2026101202)
                samples = []
                for stratum in strata:
                    values = np.array([r['delta'] for r in family_delta if r['stratum'] == stratum])
                    samples.append(values[rng.integers(0, len(values), size=(10000, len(values)))].sum(axis=1))
                delta = np.array([r['delta'] for r in family_delta])
                pairs[a + '-' + b] = dict(independent_families=len(delta), delta=float(delta.mean()) if len(delta) else None,
                    CI95=[float(x) for x in np.quantile(sum(samples) / len(delta), [.025, .975])] if len(delta) else None,
                    wins=int((delta < -1e-12).sum()), ties=int((np.abs(delta) <= 1e-12).sum()), losses=int((delta > 1e-12).sum()))
            results[f'{n}-species:n{sites}'] = dict(methods=methods, pairs=pairs)
    report = dict(experimental=True, known_MSC_parameters=True, no_general_superiority_claim=True,
        total_executions=len(rows), statuses=dict(Counter(r['status'] for r in rows)), results=results)
    dump(BASE / 'analysis.json', report)
    dump(ROOT / 'docs/validation/msc-search-study-summary.json', report)
    for key, value in results.items():
        print(key, {m: round(v['RF'], 4) for m, v in value['methods'].items()}, 'sum-sequence', value['pairs']['sum-sequence'])


def verify():
    from msc_reference_verify import dense_msc, native
    protocol = check_frozen()
    rows = json.loads((BASE / 'results.json').read_text())
    assert len(rows) == 288 and all(r['status'] in ['success', 'partial'] for r in rows)
    maximum = 0.
    for d in json.loads((BASE / 'datasets.json').read_text()):
        if d['sites'] != 100 or d['start'] != 'NJ':
            continue
        data = ROOT / d['directory']
        truth = (data / 'truth.nwk').read_text()
        species = (data / 'species.nwk').read_text()
        mapping = dict(line.split() for line in (data / 'mapping.tsv').read_text().splitlines()[1:])
        got = native(ROOT / 'build/aioi_msc_reference', BASE / 'verification', species, mapping, {'truth': truth}, d['family'])['truth']
        delta = abs(got['log_probability'] - math.log(dense_msc(species, truth, mapping)))
        assert delta < 2e-9
        maximum = max(maximum, delta)
    for r in rows:
        record = r['record']
        assert r['exit_code'] == (6 if record['partial'] else 0)
        assert record['evaluations'] <= protocol['inference_caps']['evaluations']
        assert abs(record['objective'] - record['log_sequence'] - record['log_reconciliation']) < 1e-8
        assert abs(record['trace'][-1] - record['objective']) < 1e-7
        assert all(b >= a - 1e-8 for a, b in zip(record['trace'], record['trace'][1:]))
        weights = record['conditional_root_weights']
        if r['method'] == 'sequence':
            assert not weights and not record['root_inferred'] and record['log_reconciliation'] == 0
        else:
            assert len(weights) == 2 * r['species'] - 3
            assert abs(sum(w['weight'] for w in weights) - 1) < 1e-10
            expected = max(w['log_probability'] for w in weights) if r['method'] == 'max' else math.log(sum(math.exp(w['log_probability']) for w in weights))
            assert abs(expected - record['log_reconciliation']) < 1e-9
    result = dict(status='passed',executions_verified=len(rows), independent_dense_cases=24,
        maximum_dense_log_delta=maximum, frozen_source_binary_inputs_verified=True,
        objective_trace_root_weights_and_budget_verified=True)
    dump(ROOT / 'docs/validation/msc-search-study-verification.json', result)
    dump(BASE / 'result-sha256.json', {str(p.relative_to(BASE)): sha(p) for p in sorted(BASE.rglob('*'))
        if p.is_file() and p.name not in ['result-sha256.json', 'input-sha256.json']})
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['setup', 'run', 'analyze', 'verify'])
    args = parser.parse_args()
    globals()[args.action]()
