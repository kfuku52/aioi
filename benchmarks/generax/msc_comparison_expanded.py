"""Prespecified expanded, paired MSC/sequence/DTL/DTLX/GeneRax comparison.

All inputs and implementations freeze before generation. This macOS benchmark
uses /usr/bin/time -l; neither Python nor external GeneRax is a product dependency.
"""
import argparse
import hashlib
import json
import math
import os
import platform
import re
import signal
import subprocess
import time
from collections import Counter
from pathlib import Path

from msc_search_study import species_tree, sequences, random_start, dump, sha
from trees import parse, summary, nj_start, metrics, self_test

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'benchmarks/results/msc-comparison-expanded'
MSC = ROOT / 'build/aioi_msc_search'
AIOI = ROOT / 'build/aioi'
GENERAX = ROOT / '.bench-deps/GeneRax-2.1.3/bin/generax'
METHODS = ['sequence', 'MSC_max', 'MSC_sum', 'aioi_DTL', 'aioi_DTLX', 'GeneRax_DTL']
ENVIRONMENT = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1')


def source_hashes():
    files = [Path(__file__), ROOT / 'CMakeLists.txt', ROOT / 'dependencies.lock.json',
             ROOT / 'benchmarks/msc_search.cpp', ROOT / 'benchmarks/msc_reference.cpp',
             ROOT / 'benchmarks/generax/msc_search_study.py', ROOT / 'benchmarks/generax/trees.py',
             ROOT / 'benchmarks/generax/msc_reference_verify.py']
    files += [p for folder in ['src', 'include', 'cmake'] for p in (ROOT / folder).rglob('*') if p.is_file()]
    return {str(p.relative_to(ROOT)): sha(p) for p in sorted(files)}


def binary_hashes():
    return {str(p.relative_to(ROOT)): sha(p) for p in [MSC, AIOI, GENERAX,
        ROOT / 'build/aioi_msc_reference', ROOT / 'build/lib/libhmsbeagle.1.dylib',
        ROOT / 'build/lib/libhmsbeagle-cpu.41.so']}


def frozen(check_inputs=True):
    protocol = json.loads((BASE / 'protocol.json').read_text())
    for label in ['source_sha256', 'binary_sha256']:
        for name, digest in protocol[label].items():
            assert sha(ROOT / name) == digest, f'Frozen implementation changed: {name}'
    if check_inputs:
        for name, digest in json.loads((BASE / 'input-sha256.json').read_text()).items():
            assert sha(BASE / name) == digest, f'Frozen input changed: {name}'
    return protocol


def setup():
    import msprime
    import numpy as np
    assert not BASE.exists(), 'Preserve existing study. Use a fresh --directory.'
    self_test()
    BASE.mkdir(parents=True)
    protocol = dict(study='msc-comparison-expanded', seed=2026101301,
        species=[4, 8], shapes=['balanced', 'ladder'], intervals=[.05, .5, 2.],
        independent_genealogies_per_cell=10, independent_genealogies=120,
        sites=[100, 500], starts=['NJ', 'random'], methods=METHODS,
        inputs=480, executions=2880, threads=1,
        wall_cap_seconds=15, native_evaluation_cap=200000, rounds=100, SPR_radius=5,
        MSC_search='Previous branch passes and top-8 joint/top-4 sequence shortlist unchanged.',
        aioi_search='Existing ML CLI, sequence seed on, root eta profile on, 24 candidate refinements; no penalty.',
        GeneRax_search='Pinned 2.1.3, UndatedDTL, SPR radius 5, seed 0, rates estimated; no evaluation-count option.',
        order='Serial, rotate method order by input index; one common external wall deadline.',
        asymmetry='Only MSC receives known coalescent branches; DTL/DTLX/GeneRax receive the same rooted species topology and ignore branch lengths.',
        model_limits='MSC is a single-copy topology prior, not gene-time/sequence joint integration or DTL+MSC.',
        sequence_model='JC; true gene branches = coalescent times * 0.1; fixed JC in every method.',
        MSC_population_size=1, MSC_ploidy=1, true_D=0, true_T=0, true_L=0,
        genealogy_selection='none; independent draws irrespective of realized discordance',
        primary='Unrooted normalized RF: paired family means over the two starts, separately by size and site count.',
        primary_pairs=[['MSC_sum', 'sequence'], ['MSC_sum', 'aioi_DTL'], ['MSC_sum', 'aioi_DTLX'], ['MSC_sum', 'GeneRax_DTL']],
        uncertainty='10000 paired bootstrap draws; both fixed-cell stratified and pooled family CIs prespecified; no starts/sites pseudoreplication.',
        missing='All failures/partial/timeouts retained. Paired estimates require both starts for both methods; report missing counts.',
        secondary=['root accuracy excluding sequence', 'quartet error', 'wall time and peak RSS',
                   'initial-start sensitivity', 'positive fitted transfer propensity (not transfer-event detection)'],
        transfer_rate_thresholds=[1e-6, .001, .01],
        no_general_superiority_claim=True, no_product_MSC_implemented=True,
        versions=dict(msprime=msprime.__version__, numpy=np.__version__, python=platform.python_version(),
                      GeneRax='2.1.3', GeneRax_commit='56f3ed0fb55a6e57397d2816348b70e4c31a3890'),
        machine=platform.machine(), platform=platform.platform(),
        source_sha256=source_hashes(), binary_sha256=binary_hashes())
    dump(BASE / 'protocol.json', protocol)
    data = []
    for n in protocol['species']:
        labels = list('ABCDEFGH'[:n])
        for shape in protocol['shapes']:
            for interval in protocol['intervals']:
                species = species_tree(labels, interval, shape)
                demography = msprime.Demography.from_species_tree(species, initial_size=1,
                    generation_time=1, time_units='yr')
                for replicate in range(protocol['independent_genealogies_per_cell']):
                    seed = protocol['seed'] + len(data) // 4 * 1000
                    family = f'msc{n}-{shape}-t{interval}-{replicate:02d}'
                    folder = BASE / 'data' / family
                    folder.mkdir(parents=True)
                    genealogy = msprime.sim_ancestry(samples={s: 1 for s in labels},
                        demography=demography, ploidy=1, recombination_rate=0,
                        sequence_length=1, random_seed=seed)
                    leaf_labels = {u: genealogy.population(genealogy.node(u).population).metadata['name'].lower()
                                   for u in genealogy.samples()}
                    nodes, root = parse(genealogy.first().as_newick(node_labels=leaf_labels))
                    def emit(i):
                        text = nodes[i]['label'] if not nodes[i]['children'] else '(' + ','.join(emit(c) for c in nodes[i]['children']) + ')'
                        return text + (';' if i == root else ':' + format(nodes[i]['length'] * .1, '.17g'))
                    truth = emit(root)
                    (folder / 'species.nwk').write_text(species + '\n')
                    (folder / 'truth.nwk').write_text(truth + '\n')
                    (folder / 'mapping.tsv').write_text('gene\tspecies\n' + ''.join(f'{s.lower()}\t{s}\n' for s in labels))
                    (folder / 'mapping.link').write_text(''.join(f'{s.lower()} {s}\n' for s in labels))
                    genealogy.dump(str(folder / 'ancestry.trees'))
                    dump(folder / 'history.json', dict(seed=seed, species=n, shape=shape, interval=interval,
                        selection='none', D=0, T=0, L=0, population_size=1, ploidy=1))
                    dna = sequences(truth, 500, np.random.default_rng(seed + 500))
                    for sites in protocol['sites']:
                        short = {g: s[:sites] for g, s in dna.items()}
                        (folder / f'n{sites}.fasta').write_text(''.join(f'>{g}\n{s}\n' for g, s in sorted(short.items())))
                        for start in protocol['starts']:
                            initial = nj_start(short, seed + sites) if start == 'NJ' else random_start(short, seed + 555)
                            (folder / f'n{sites}.{start}.nwk').write_text(initial)
                            data.append(dict(id=f'{family}-n{sites}-{start}', family=family, species=n,
                                sites=sites, start=start, shape=shape, interval=interval,
                                stratum=f'{shape}-t{interval}', directory=str(folder.relative_to(ROOT))))
    assert len(data) == protocol['inputs']
    dump(BASE / 'datasets.json', data)
    dump(BASE / 'input-sha256.json', {str(p.relative_to(BASE)): sha(p) for p in sorted(BASE.rglob('*')) if p.is_file()})
    print(f'Frozen {len(data)} inputs / 120 independent genealogies / 2880 executions', flush=True)


def command(d, method, out, protocol):
    data = ROOT / d['directory']
    species, mapping = data / 'species.nwk', data / 'mapping.tsv'
    initial, alignment = data / f'n{d["sites"]}.{d["start"]}.nwk', data / f'n{d["sites"]}.fasta'
    if method in ['sequence', 'MSC_max', 'MSC_sum']:
        criterion = method.removeprefix('MSC_')
        return [str(MSC), 'infer', str(species), str(mapping), str(alignment), str(initial),
            'coalescent', criterion, str(out / 'msc'), str(protocol['native_evaluation_cap']), str(protocol['wall_cap_seconds'])]
    if method.startswith('aioi_'):
        model = method.removeprefix('aioi_')
        cmd = [str(AIOI), 'infer', '--species-tree', str(species), '--gene-tree', str(initial),
            '--alignment', str(alignment), '--mapping', str(mapping), '--datatype', 'dna', '--model', 'JC',
            '--parameter-mode', 'ml', '--reconciliation', model, '--dtl-mode', 'undated',
            '--species-units', 'topology', '--origin', 'uniform', '--ascertainment', 'at-least-one',
            '--root-search', 'all', '--topology-moves', 'spr', '--spr-radius', '5',
            '--candidate-refinements', '24', '--max-evaluations', str(protocol['native_evaluation_cap']),
            '--max-rounds', str(protocol['rounds']), '--root-support', 'off', '--threads', '1',
            '--seed', '0', '--prefix', str(out / 'aioi')]
        return cmd + (['--x-rate', 'auto'] if model == 'DTLX' else [])
    (out / 'families.txt').write_text(f'[FAMILIES]\n- family\nstarting_gene_tree = {initial}\n'
        f'alignment = {alignment}\nmapping = {data / "mapping.link"}\nsubst_model = JC\n')
    return [str(GENERAX), '--families', str(out / 'families.txt'), '--species-tree', str(species),
        '--strategy', 'SPR', '--rec-model', 'UndatedDTL', '--prefix', str(out / 'generax'),
        '--seed', '0', '--max-spr-radius', '5', '--dup-rate', '0.1', '--loss-rate', '0.2', '--transfer-rate', '0.1']


def execute(d, method, protocol):
    out = BASE / 'runs' / d['id'] / method
    if (out / 'result.json').exists():
        return json.loads((out / 'result.json').read_text())
    assert not out.exists(), f'Inspect incomplete output before retrying: {out}'
    out.mkdir(parents=True)
    cmd = command(d, method, out, protocol)
    dump(out / 'command.json', dict(argv=cmd, wall_cap_seconds=protocol['wall_cap_seconds'],
        threads=1, env_overrides={k: ENVIRONMENT[k] for k in ['OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS']}))
    started = time.perf_counter()
    expired = False
    with (out / 'stdout.log').open('w') as stdout, (out / 'stderr.log').open('w') as stderr:
        process = subprocess.Popen(['/usr/bin/time', '-l'] + cmd, stdout=stdout, stderr=stderr,
            env=ENVIRONMENT, start_new_session=True)
        try:
            code = process.wait(timeout=protocol['wall_cap_seconds'])
        except subprocess.TimeoutExpired:
            expired = True
            os.killpg(process.pid, signal.SIGKILL)
            code = process.wait()
    elapsed = time.perf_counter() - started
    memory = re.search(r'(\d+)\s+maximum resident set size', (out / 'stderr.log').read_text())
    row = dict(**d, method=method, exit_code=code, status='timeout' if expired else 'success' if code == 0 else
        'partial' if code == 6 and method != 'GeneRax_DTL' else 'failed', wall_seconds=elapsed,
        peak_rss_bytes=int(memory.group(1)) if memory else None, output_directory=str(out.relative_to(ROOT)))
    if row['status'] in ['success', 'partial']:
        try:
            if method in ['sequence', 'MSC_max', 'MSC_sum']:
                record = json.loads((out / 'msc.run.json').read_text())
                tree_path = out / 'msc.gene_tree.nwk'
                row.update(record=record, scores=dict(log_sequence=record['log_sequence'],
                    log_reconciliation=record['log_reconciliation'], objective_value=record['objective']))
            elif method.startswith('aioi_'):
                record = json.loads((out / 'aioi.run.json').read_text())
                tree_path = out / 'aioi.gene_tree.nwk'
                row.update(scores=record['scores'], search=record['search'], estimated_model=record['model'],
                           parameter_diagnostics=record['parameter_diagnostics'])
            else:
                stats = (out / 'generax/results/family/stats.txt').read_text()
                likelihoods = [float(v) for v in stats.splitlines()[0].split()]
                rates = [float(v) for v in re.search(r'Reconciliation rates = ([^\n]*)', stats).group(1).split()]
                assert len(likelihoods) == 2 and len(rates) == 3
                tree_path = out / 'generax/results/family/geneTree.newick'
                row.update(scores=dict(log_sequence=likelihoods[0], log_reconciliation=likelihoods[1],
                    objective_value=sum(likelihoods)), estimated_model=dict(reconciliation='DTL',
                    dtl_parameters=dict(duplication=rates[0], loss=rates[1], transfer=rates[2])))
            tree = tree_path.read_text()
            row.update(tree=tree, tree_path=str(tree_path.relative_to(ROOT)), tree_sha256=sha(tree_path),
                metrics=metrics(parse((ROOT / d['directory'] / 'truth.nwk').read_text()), parse(tree)))
            if method == 'sequence':
                for key in ['root_correct', 'rooted_rf', 'rooted_rf_normalized', 'rooted_tree_exact']:
                    row['metrics'][key] = None
        except (ValueError, OSError, AssertionError, AttributeError, KeyError) as e:
            row.update(status='output-error', output_error=str(e))
    dump(out / 'result.json', row)
    return row


def run():
    protocol = frozen()
    rows = []
    for index, d in enumerate(json.loads((BASE / 'datasets.json').read_text())):
        offset = index % len(METHODS)
        for method in METHODS[offset:] + METHODS[:offset]:
            rows.append(execute(d, method, protocol))
        dump(BASE / 'progress.json', dict(inputs_completed=index + 1, inputs=protocol['inputs'],
            executions_completed=len(rows), statuses=dict(Counter(r['status'] for r in rows)), last_input=d['id']))
        print(f'Completed {index + 1}/{protocol["inputs"]}: {d["id"]} | {dict(Counter(r["status"] for r in rows))}', flush=True)
    dump(BASE / 'results.json', rows)


def paired(group, a, b):
    import numpy as np
    families = []
    for family in sorted({r['family'] for r in group}):
        by_method = {m: {r['start']: r for r in group if r['family'] == family and r['method'] == m and 'metrics' in r}
                     for m in [a, b]}
        if not all(len(by_method[m]) == 2 for m in [a, b]):
            continue
        delta = np.mean([by_method[a][s]['metrics']['unrooted_rf_normalized'] - by_method[b][s]['metrics']['unrooted_rf_normalized']
                         for s in ['NJ', 'random']])
        families.append(dict(family=family, stratum=by_method[a]['NJ']['stratum'], delta=float(delta)))
    values = np.array([r['delta'] for r in families])
    if not len(values):
        return dict(independent_families=0, delta=None, CI95_stratified=None, CI95_pooled=None)
    rng = np.random.default_rng(2026101302)
    pooled = values[rng.integers(0, len(values), size=(10000, len(values)))].mean(axis=1)
    sums = np.zeros(10000)
    for stratum in sorted({r['stratum'] for r in families}):
        v = np.array([r['delta'] for r in families if r['stratum'] == stratum])
        sums += v[rng.integers(0, len(v), size=(10000, len(v)))].sum(axis=1)
    return dict(independent_families=len(values), missing_families=len({r['family'] for r in group}) - len(values),
        delta=float(values.mean()), CI95_stratified=[float(v) for v in np.quantile(sums / len(values), [.025, .975])],
        CI95_pooled=[float(v) for v in np.quantile(pooled, [.025, .975])],
        wins=int((values < -1e-12).sum()), ties=int((np.abs(values) <= 1e-12).sum()), losses=int((values > 1e-12).sum()))


def analyze():
    import numpy as np
    protocol = frozen()
    rows = json.loads((BASE / 'results.json').read_text())
    assert len(rows) == protocol['executions'] and len({(r['id'], r['method']) for r in rows}) == len(rows)
    report = {}
    for n in protocol['species']:
        for sites in protocol['sites']:
            group = [r for r in rows if r['species'] == n and r['sites'] == sites]
            methods = {}
            for method in METHODS:
                subset = [r for r in group if r['method'] == method]
                valid = [r for r in subset if 'metrics' in r]
                by_family = {}
                for r in valid:
                    by_family.setdefault(r['family'], {})[r['start']] = r
                both = [v for v in by_family.values() if len(v) == 2]
                parameters = [r['estimated_model']['dtl_parameters'] for r in valid if 'estimated_model' in r]
                methods[method] = dict(inputs=len(subset), valid=len(valid), statuses=dict(Counter(r['status'] for r in subset)),
                    RF=float(np.mean([r['metrics']['unrooted_rf_normalized'] for r in valid])) if valid else None,
                    quartet_error=float(np.mean([r['metrics']['quartet_error'] for r in valid])) if valid else None,
                    exact=sum(r['metrics']['topology_exact'] for r in valid),
                    root_correct=sum(r['metrics']['root_correct'] for r in valid) if method != 'sequence' else None,
                    mean_seconds=float(np.mean([r['wall_seconds'] for r in subset])),
                    median_seconds=float(np.median([r['wall_seconds'] for r in subset])),
                    max_rss_bytes=max((r['peak_rss_bytes'] or 0) for r in subset),
                    RF_by_start={s: float(np.mean([r['metrics']['unrooted_rf_normalized'] for r in valid if r['start'] == s]))
                                 if any(r['start'] == s for r in valid) else None
                                 for s in ['NJ', 'random']},
                    initial_start_disagreeing_topologies=sum(summary(parse(v['NJ']['tree']))[2] != summary(parse(v['random']['tree']))[2] for v in both),
                    initial_start_complete_pairs=len(both),
                    fitted_transfer_fraction={str(t): sum(p['transfer'] > t for p in parameters) / len(parameters)
                                              for t in protocol['transfer_rate_thresholds']} if parameters else None,
                    mean_fitted_transfer=float(np.mean([p['transfer'] for p in parameters])) if parameters else None)
            pairs = {a + '-' + b: paired(group, a, b) for a, b in protocol['primary_pairs'] +
                     [['MSC_sum', 'MSC_max'], ['aioi_DTLX', 'aioi_DTL'], ['GeneRax_DTL', 'aioi_DTL']]}
            by_condition = {}
            for shape in protocol['shapes']:
                for interval in protocol['intervals']:
                    subgroup = [r for r in group if r['shape'] == shape and r['interval'] == interval]
                    by_condition[f'{shape}:t{interval}'] = {m: float(np.mean([r['metrics']['unrooted_rf_normalized']
                        for r in subgroup if r['method'] == m and 'metrics' in r]))
                        if any(r['method'] == m and 'metrics' in r for r in subgroup) else None for m in METHODS}
            report[f'{n}-species:n{sites}'] = dict(methods=methods, pairs=pairs, RF_by_stratum=by_condition)
    record = dict(study=protocol['study'], independent_genealogies=protocol['independent_genealogies'],
        executions=len(rows), statuses=dict(Counter(r['status'] for r in rows)), extra_information_for_MSC=True,
        no_general_superiority_claim=True, results=report)
    dump(BASE / 'analysis.json', record)
    dump(ROOT / 'docs/validation/msc-expanded-summary.json', record)
    for key, result in report.items():
        print(key, {m: round(v['RF'], 4) for m, v in result['methods'].items()}, flush=True)
        print('sum-GeneRax', result['pairs']['MSC_sum-GeneRax_DTL'], flush=True)


def verify():
    import dendropy
    import jsonschema
    from dendropy.calculate import treecompare
    from msc_reference_verify import dense_msc, native
    protocol = frozen()
    rows = json.loads((BASE / 'results.json').read_text())
    assert len(rows) == protocol['executions']
    schema = json.loads((ROOT / 'schemas/run.schema.json').read_text())
    output = BASE / 'verification'
    output.mkdir(exist_ok=True)
    score_error = dense_error = external_sequence_error = 0.
    RF_checks = fixed_checks = dense_checks = external_sequence_checks = 0
    for r in rows:
        if 'metrics' not in r:
            continue
        truth = (ROOT / r['directory'] / 'truth.nwk').read_text()
        tree_path = ROOT / r['tree_path']
        assert sha(tree_path) == r['tree_sha256'] and tree_path.read_text() == r['tree']
        actual = metrics(parse(truth), parse(r['tree']))
        for key in ['unrooted_rf', 'unrooted_rf_normalized', 'quartet_error', 'topology_exact']:
            assert actual[key] == r['metrics'][key]
        for rooted, key in [(False, 'unrooted_rf'), (True, 'rooted_rf')]:
            ns = dendropy.TaxonNamespace()
            kw = dict(schema='newick', taxon_namespace=ns, rooting='force-rooted' if rooted else 'force-unrooted')
            a, b = dendropy.Tree.get(data=truth, **kw), dendropy.Tree.get(data=r['tree'], **kw)
            a.encode_bipartitions(); b.encode_bipartitions()
            assert treecompare.symmetric_difference(a, b) == actual[key]
            RF_checks += 1
        if r['method'] in ['sequence', 'MSC_max', 'MSC_sum']:
            rec = r['record']
            assert rec['evaluations'] <= protocol['native_evaluation_cap']
            assert r['exit_code'] == (6 if rec['partial'] else 0)
            assert abs(rec['objective'] - rec['log_sequence'] - rec['log_reconciliation']) < 1e-8
            assert abs(rec['trace'][-1] - rec['objective']) < 1e-7
            assert all(b >= a - 1e-8 for a, b in zip(rec['trace'], rec['trace'][1:]))
            weights = rec['conditional_root_weights']
            if r['method'] == 'sequence':
                assert not weights and not rec['root_inferred'] and rec['log_reconciliation'] == 0
            else:
                assert len(weights) == 2 * r['species'] - 3
                assert abs(sum(w['weight'] for w in weights) - 1) < 1e-10
                expected = max(w['log_probability'] for w in weights) if r['method'] == 'MSC_max' else math.log(sum(math.exp(w['log_probability']) for w in weights))
                assert abs(expected - rec['log_reconciliation']) < 1e-8
        elif r['method'].startswith('aioi_'):
            out = ROOT / r['output_directory']
            rec = json.loads((out / 'aioi.run.json').read_text())
            jsonschema.validate(rec, schema)
            assert rec['model']['substitution'] == 'JC' and rec['model']['parameter_mode'] == 'ml'
            assert rec['search']['evaluations'] <= protocol['native_evaluation_cap']
            trace = [json.loads(line)['objective'] for line in (out / 'aioi.search.jsonl').read_text().splitlines()]
            assert all(b >= a - 1e-8 for a, b in zip(trace, trace[1:]))
            assert abs(trace[-1] - rec['scores']['objective_value']) < 1e-7
            rates = output / 'rates.json'
            dump(rates, {k: rec['model']['dtl_parameters'][k] for k in ['duplication', 'transfer', 'loss']})
            data = ROOT / r['directory']
            cmd = [str(AIOI), 'evaluate', '--parameter-mode', 'fixed', '--datatype', 'dna', '--model', 'JC',
                '--species-tree', str(data / 'species.nwk'), '--gene-tree', str(tree_path),
                '--alignment', str(data / f'n{r["sites"]}.fasta'), '--mapping', str(data / 'mapping.tsv'),
                '--species-units', 'topology', '--dtl-mode', 'undated', '--reconciliation', rec['model']['reconciliation'],
                '--origin', rec['model']['origin']['mode'], '--ascertainment', rec['model']['ascertainment'],
                '--dtl-parameters', str(rates)]
            if r['method'] == 'aioi_DTLX':
                cmd += ['--x-rate', f'fixed:{rec["model"]["eta"]:.17g}']
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=15, env=ENVIRONMENT)
            assert result.returncode == 0, result.stderr
            fresh = json.loads(result.stdout)
            for key in ['log_sequence', 'log_reconciliation', 'objective_value']:
                error = abs(fresh['scores'][key] - rec['scores'][key])
                assert error < 1e-7
                score_error = max(score_error, error)
            fixed_checks += 1
        else:
            data = ROOT / r['directory']
            cmd = [str(AIOI), 'evaluate', '--parameter-mode', 'fixed', '--reconciliation', 'none',
                '--datatype', 'dna', '--model', 'JC', '--species-tree', str(data / 'species.nwk'),
                '--gene-tree', str(tree_path), '--alignment', str(data / f'n{r["sites"]}.fasta'),
                '--mapping', str(data / 'mapping.tsv'), '--species-units', 'topology']
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=15, env=ENVIRONMENT)
            assert result.returncode == 0, result.stderr
            value = json.loads(result.stdout)['scores']['log_sequence']
            error = abs(value - r['scores']['log_sequence'])
            assert error < .05, (r['id'], value, r['scores']['log_sequence'])
            external_sequence_error = max(external_sequence_error, error)
            external_sequence_checks += 1
    for d in json.loads((BASE / 'datasets.json').read_text()):
        if d['sites'] != 100 or d['start'] != 'NJ':
            continue
        folder = ROOT / d['directory']
        species, truth = (folder / 'species.nwk').read_text(), (folder / 'truth.nwk').read_text()
        mapping = dict(line.split() for line in (folder / 'mapping.tsv').read_text().splitlines()[1:])
        got = native(ROOT / 'build/aioi_msc_reference', output / 'dense', species, mapping, {'truth': truth}, d['family'])['truth']
        error = abs(got['log_probability'] - math.log(dense_msc(species, truth, mapping)))
        assert error < 2e-9
        dense_error = max(dense_error, error); dense_checks += 1
    record = dict(status='passed', all_inputs_sources_binaries_unchanged=True, executions=len(rows),
        execution_statuses=dict(Counter(r['status'] for r in rows)), independent_RF_checks=RF_checks,
        fixed_final_parameter_reevaluations=fixed_checks, maximum_fixed_score_error=score_error,
        GeneRax_JC_sequence_checks=external_sequence_checks, maximum_rounded_GeneRax_JC_difference=external_sequence_error,
        independent_dense_MSC_checks=dense_checks, maximum_dense_log_error=dense_error,
        DendroPy_version=dendropy.__version__)
    dump(BASE / 'verification.json', record)
    dump(ROOT / 'docs/validation/msc-expanded-verification.json', record)
    dump(BASE / 'result-sha256.json', {str(p.relative_to(BASE)): sha(p) for p in sorted(BASE.rglob('*'))
        if p.is_file() and p.name not in ['result-sha256.json', 'input-sha256.json']})
    print(json.dumps(record, indent=2), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['setup', 'run', 'analyze', 'verify'])
    parser.add_argument('--directory', type=Path, default=BASE)
    args = parser.parse_args()
    BASE = args.directory.resolve()
    globals()[args.action]()
