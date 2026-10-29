"""Refresh one public ML configuration per model; verify exact GeneRax reuse.

Development-only. Preserve the historical runs, keys, timing dates and inventories.
Use register, run, verify in order under the shared execution gateway.
"""
import argparse
from collections import Counter
import copy
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

import fair_compare as f

METHODS = ('GeneRax_DL', 'GeneRax_DTL', 'aioi_DL', 'aioi_DLX', 'aioi_DTL', 'aioi_DTLX')
NATIVE = METHODS[2:]
DEFAULT_SOURCE = Path('/opt/benchmark/user/repos/aioi/benchmarks/results/dtlx-stability-20261027/confirmation/execution')
STATUSES = ('success', 'partial', 'failed', 'timeout', 'late-output', 'output-error', 'missing', 'unavailable')


def engine_matches(actual, recorded):
    # The unpublished historical collector stored one descriptive annotation.
    # Preserve it in the old key; executable/path/library hashes remain exact.
    if actual == recorded:
        return True
    if recorded.get('loader_policy') != 'actual_macos_LC_RPATH_and_core_relative_CPU_plugin':
        return False
    return actual == {k: v for k, v in recorded.items() if k != 'loader_policy'}


def stamp():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def command(d, method, engine, cfg, folder):
    args = f.command(d, method, Path(engine['path']), cfg, folder)
    if method.startswith('aioi'):
        args += ['--traceback-mode', 'viterbi_derivation']
    else:
        args.remove('--do-not-reconcile')
        args += ['--transfer-constraint', 'PARENTS']
    return args


def check_reused(row, d, engine, cfg):
    """Reject any changed input, command, engine, collector or output inventory."""
    key = row['key']
    if f.digest(key) != row['key_sha256']:
        raise ValueError('Historical key digest changed')
    folder = Path(row['measurement']['folder'])
    if f.inventory(folder) != row['inventory']:
        raise ValueError('Historical output inventory changed')
    if key['engine'] != engine or key['inputs'] != {k: f.sha(p) for k, p in d['paths'].items() if k != 'truth'}:
        raise ValueError('Historical engine/input mismatch')
    expected = command(d, row['method'], engine, cfg, folder)
    expected[expected.index('--families') + 1] = key['command'][key['command'].index('--families') + 1]
    if expected != key['command'] or key['command'] != f.read(folder / 'command.json'):
        raise ValueError('Historical command mismatch')
    if key['budget'] != cfg['budget_seconds'] or key['collector'] != f.function_hash(f.__file__, 'execute'):
        raise ValueError('Historical budget/collector mismatch')
    if row['repetition'] != key['repetition']:
        raise ValueError('Historical repetition mismatch')
    for p, h in key['generated_configs'].items():
        if f.sha(p) != h:
            raise ValueError('Historical generated config changed')
    config = Path(expected[expected.index('--families') + 1])
    mapping = config.with_name('mapping.link')
    if config.read_text() != f.families_text(d, mapping) or mapping.read_text() != d['mapping_link']:
        raise ValueError('Historical GeneRax input conversion changed')


def register(base, source, binary):
    if (base / 'protocol.json').exists():
        raise FileExistsError('Use a new output directory; preserve previous epochs')
    old = f.read(source / 'protocol.json')
    cfg = copy.deepcopy(old['config'])
    data = f.datasets(cfg)
    if data != old['datasets'] or len(data) != 48 or len({d['family'] for d in data}) != 48:
        raise ValueError('Expected unchanged48-family confirmation cohort')
    if Counter(d['regime'] == 'DCSstress' for d in data) != {False: 24, True: 24}:
        raise ValueError('IID/stress scope changed')
    # The truth/history and admission manifests matter as well as execution inputs.
    cohort = Path(cfg['sources'][0]['directory'])
    input_manifest = f.read(cohort / 'input-sha256.json')
    for p, h in input_manifest.items():
        if f.sha(cohort / p) != h:
            raise ValueError('Frozen cohort mutation: ' + p)
    engines = dict(aioi=f.engine(binary), GeneRax=old['engines']['GeneRax'])
    if not all(e['available'] for e in engines.values()) or not engine_matches(f.engine(Path(engines['GeneRax']['path'])), engines['GeneRax']):
        raise ValueError('Required engine unavailable or GeneRax changed')
    release = f.read(base / 'release/receipt.json')
    if release['status'] != 'pass' or engines['aioi']['executable_sha256'] != release['binary_sha256']:
        raise ValueError('Actual binary does not match successful delivery')
    for p, h in release['source'].items():
        if f.sha(f.ROOT / p) != h:
            raise ValueError('Delivered source changed: ' + p)
    published = f.read(f.ROOT / 'docs/validation/interaction-publication-20261027/release-receipt.json')
    if release['source'] != published['source']:
        raise ValueError('Current sources differ from published0.1.24')
    choices = [dict(name=m, model=m, engine='GeneRax' if m.startswith('GeneRax') else 'aioi', mode='off', penalty=0.) for m in METHODS]
    native_host = f.host()
    # Preserve the old host/timing identity instead of assigning a fresh key.
    for k in ('platform', 'processor', 'threads', 'environment', 'collector'):
        if old['host'][k] != native_host[k]:
            raise ValueError('Cached GeneRax host/worker/collector mismatch: ' + k)
    rows = []
    data_by_id = {d['id']: d for d in data}
    for index, original in enumerate(f.read(source / 'results.json')):
        if not original['method'].startswith('GeneRax'):
            continue
        check_reused(original, data_by_id[original['dataset']], engines['GeneRax'], cfg)
        row = copy.deepcopy(original)
        row.update(reused=True, original_source=str(source / 'results.json'), original_row=index)
        rows.append(row)
    if len(rows) != 288 or {(r['dataset'], r['method'], r['repetition']) for r in rows} != {(d['id'], m, r) for d in data for m in METHODS[:2] for r in range(3)}:
        raise ValueError('Historical GeneRax matrix incomplete')
    warmups = []
    for p in sorted((source / 'inputs').glob('*-r-1-GeneRax_*/receipt.json')):
        row = f.read(p)
        check_reused(row, data_by_id[row['dataset']], engines['GeneRax'], cfg)
        row.update(reused=True, original_source=str(p))
        warmups.append(row)
    if len(warmups) != 96:
        raise ValueError('Historical GeneRax warmup matrix incomplete')
    protocol = dict(schema='aioi-latest-six-refresh-1', registered_at=stamp(), phase='confirmation',
        commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=f.ROOT, text=True).strip(),
        version=release['version'], config=cfg, datasets=data, choices=choices, engines=engines, host=native_host,
        design=dict(repetitions=3, warmups=1), original_protocol=str(source / 'protocol.json'),
        original_protocol_sha256=f.sha(source / 'protocol.json'), source_sha256=release['source'],
        pipeline_sha256={p: f.sha(Path(__file__).parent / p) for p in ('latest_six_refresh.py', 'fair_compare.py', 'dlx_six_study.py', 'event_improvement_study.py', 'event_improvement_analysis.py', 'event_accuracy.py', 'event_counts.py', 'trees.py')},
        methods=METHODS, decision='Exactly one standard ML configuration per model; X penalty0 and event companion off; no calibration or variant selection.',
        cohort='Same48 prior confirmation families, IID24/stress24; a refreshed regression comparison, not a new independent cohort.',
        timing='Fresh native commands serial;1 warmup+3 repeats, four-model cyclic order balanced across families; GeneRax historical timings retained, not contemporaneous speed evidence.',
        chart_grain='One family; runtime is the median of3 measured repetitions. F1/recall boxes use common truth-positive subsets; undefined precision is missing, not zero.',
        background='Shared non-idle M2 Max; existing inference and virtualization/background processes preserved.',
        cached_GeneRax=dict(measured=288, warmups=96, first_started_at=min(r['started_at'] for r in rows), last_started_at=max(r['started_at'] for r in rows), original_host=old['host']))
    f.dump(base / 'protocol.json', protocol)
    f.dump(base / 'reused-rows.json', rows)
    f.dump(base / 'reused-warmups.json', warmups)
    suite = {k: protocol[k] for k in ('schema', 'registered_at', 'commit', 'version', 'methods', 'decision', 'cohort', 'config', 'chart_grain')}
    suite.update(cohort_input_manifest_sha256=f.sha(cohort / 'input-sha256.json'), original_protocol_sha256=protocol['original_protocol_sha256'])
    f.dump(f.ROOT / 'benchmarks/generax/fair_latest_six_20261027_suite.json', suite)
    print(json.dumps(dict(registered=True, version=protocol['version'], families=48, native_measured=576, cached_GeneRax_measured=len(rows))), flush=True)


def unchanged(protocol):
    for p, h in protocol['source_sha256'].items():
        if f.sha(f.ROOT / p) != h:
            raise ValueError('Frozen source changed: ' + p)
    for p, h in protocol['pipeline_sha256'].items():
        if f.sha(Path(__file__).parent / p) != h:
            raise ValueError('Frozen pipeline changed: ' + p)
    for e in protocol['engines'].values():
        if not engine_matches(f.engine(Path(e['path'])), e):
            raise ValueError('Frozen engine/library changed')
    f.datasets(protocol['config'])


def run(base):
    protocol = f.read(base / 'protocol.json')
    unchanged(protocol)
    target = base / 'confirmation/execution'
    target.mkdir(parents=True, exist_ok=False)
    f.dump(target / 'protocol.json', protocol)
    rows = f.read(base / 'reused-rows.json')
    for row in f.read(base / 'reused-warmups.json'):
        receipt = target / 'inputs' / ('reused-' + row['dataset'].split(':')[-1] + '-r-1-' + row['method']) / 'receipt.json'
        receipt.parent.mkdir(parents=True)
        f.dump(receipt, row)
    by_method = {v['name']: v for v in protocol['choices']}
    cfg = protocol['config']
    for index, d in enumerate(protocol['datasets']):
        for rep in range(-1, 3):
            offset = (index + max(rep, 0)) % len(NATIVE)
            for method in NATIVE[offset:] + NATIVE[:offset]:
                folder = target / 'runs' / f'{index:04d}-r{rep}-{method}'
                args = command(d, method, protocol['engines']['aioi'], cfg, folder)
                key = dict(schema='event-improvement-execution-1', variant=by_method[method], command=args,
                    inputs={k: f.sha(p) for k, p in d['paths'].items() if k != 'truth'}, engine=protocol['engines']['aioi'],
                    host=protocol['host'], repetition=rep, budget=cfg['budget_seconds'], generated_configs={},
                    collector=f.function_hash(f.__file__, 'execute'))
                load = os.getloadavg(); started = stamp()
                measured = f.execute(args, folder, time.perf_counter() + cfg['budget_seconds'])
                if measured['status'] in ('success', 'partial') and not measured['finished_before_deadline']:
                    measured['status'] = 'late-output'
                row = dict(dataset=d['id'], family=d['family'], regime=d['regime'], method=method, repetition=rep,
                    warmup=rep < 0, measurement=measured, key=key, key_sha256=f.digest(key), inventory=f.inventory(folder),
                    started_at=started, load_before=load, load_after=os.getloadavg(), reused=False)
                receipt = target / 'inputs' / f'{index:04d}-r{rep}-{method}' / 'receipt.json'
                receipt.parent.mkdir(parents=True); f.dump(receipt, row)
                if rep >= 0:
                    rows.append(row)
        f.dump(target / 'progress.json', dict(families=index+1, total=48, measured_rows=len(rows), statuses=dict(Counter(r['measurement']['status'] for r in rows))))
        print(json.dumps(dict(families=index+1, total=48, statuses=dict(Counter(r['measurement']['status'] for r in rows)))), flush=True)
    unchanged(protocol)
    f.dump(target / 'results.json', rows)
    f.dump(target / 'finished.json', dict(finished_at=stamp(), measured_rows=len(rows)))


def verify(base):
    import event_improvement_analysis as analysis
    import jsonschema
    import numpy as np
    import dendropy
    from dendropy.calculate import treecompare
    from event_counts import CountInside, shape
    from event_accuracy import KINDS, Universe, native_events, generax_events, score, truth_events
    from conditions_verify import independent_sequence
    from trees import metrics, parse
    protocol = f.read(base / 'protocol.json')
    amendment = None
    if f.sha(__file__) == protocol['pipeline_sha256']['latest_six_refresh.py']:
        unchanged(protocol)
    else:
        # Analysis-only repairs may read immutable measurements without rerunning
        # inference. Prove the entire module except verify() is the executed AST.
        import ast
        archived = base / 'timing-pipeline/latest_six_refresh.py'
        expected = protocol['pipeline_sha256']['latest_six_refresh.py']
        if f.sha(archived) != expected:
            raise ValueError('Exact executed collector source is missing')
        old, current = [ast.parse(p.read_text()) for p in (archived, Path(__file__))]
        for tree in (old, current):
            tree.body = [n for n in tree.body if not isinstance(n, ast.FunctionDef) or n.name != 'verify']
        if ast.dump(old, include_attributes=False) != ast.dump(current, include_attributes=False):
            raise ValueError('A timing/registration function changed after measurement')
        for p, h in protocol['source_sha256'].items():
            if f.sha(f.ROOT / p) != h:
                raise ValueError('Native source changed: ' + p)
        for p, h in protocol['pipeline_sha256'].items():
            if p != 'latest_six_refresh.py' and f.sha(Path(__file__).parent / p) != h:
                raise ValueError('Other executed pipeline source changed: ' + p)
        for e in protocol['engines'].values():
            if not engine_matches(f.engine(Path(e['path'])), e):
                raise ValueError('Measured engine/library changed')
        f.datasets(protocol['config'])
        amendment = dict(reason='Parse Newick before calling trees.metrics; expand the inherited three-event collector to all five requested event kinds. Original verifier attempts failed before producing figures.',
            executed_collector_sha256=expected, final_verifier_source_sha256=f.sha(__file__),
            all_module_AST_except_verify_unchanged=True, archived_source=str(archived))
    parsed, _, collected = analysis.collect(base, 'confirmation', engine_matches=engine_matches)
    rows = f.read(base / 'confirmation/execution/results.json')
    raw = {(r['dataset'], r['method'], r['repetition']): r for r in rows}
    data = {d['id']: d for d in protocol['datasets']}
    extra = Counter(); maximum = dict(reconciliation=0., sequence=0.)
    states = {}; compared = 0; truths = {}
    for r in parsed:
        original = raw[r['dataset'], r['method'], r['repetition']]
        r['reused'] = original['reused']; r['started_at'] = original['started_at']
        if r['status'] != 'success':
            continue
        folder = Path(original['measurement']['folder']); d = data[r['dataset']]
        if d['id'] not in truths:
            source = Path(d['directory']); species = (source/'species.nwk').read_text(); history = f.read(source/'history.json')
            truths[d['id']] = (truth_events(species, history, history['blocks']), Universe(species, shape((source/'latent-H.nwk').read_text())))
        truth, universe = truths[d['id']]
        path = folder / ('aioi.gene_tree.nwk' if r['method'].startswith('aioi') else 'generax/results/family/geneTree.newick')
        if r['method'].startswith('aioi'):
            doc = f.read(r['run_path']); state = doc['reconciliation_state']
            pred = native_events(doc['outputs']['reconciliation_document'])
        else:
            prefix = folder/'generax/reconciliations/family'
            pred = generax_events(Path(str(prefix)+'_reconciliated.xml'), Path(str(prefix)+'_eventCounts.txt'))
        full_events = {k: score(truth[k], pred[k], universe, k, d['genes']-1) for k in KINDS}
        if any(full_events[k] != v for k, v in r['events'].items()):
            raise ValueError('Expanded event metrics changed an already verified score')
        r['events'] = full_events
        if r['method'].startswith('aioi'):
            if doc['software_version'] != protocol['version']:
                raise ValueError('Native version mismatch')
            if r['method'] in ('aioi_DL', 'aioi_DLX') and (state['transfer'] != 0 or r['events']['T']['predicted_events']):
                raise ValueError('DL/DLX structural transfer zero violated')
            token = f.digest(dict(state=state, model=doc['model'], scores=doc['scores'], tree=path.read_text()))
            k = r['dataset'], r['method']
            if k in states:
                if states[k] != token:
                    raise ValueError('Repeated native scientific states differ')
                compared += 1
            states[k] = token
            if r['repetition'] == 0:
                value = CountInside(state['species_tree'], state['mapping'], {k: state[k] for k in ('duplication', 'transfer', 'loss')}, state['detection'], state['origin']).evaluate(shape(state['gene_tree']), state['eta'])['log_likelihood']
                maximum['reconciliation'] = max(maximum['reconciliation'], abs(value-state['log_reconciliation']))
                maximum['sequence'] = max(maximum['sequence'], abs(independent_sequence(doc, str(path))-doc['scores']['log_sequence']))
                if max(maximum.values()) > 1e-7:
                    raise ValueError('Independent native likelihood mismatch')
                extra['independent_native_states'] += 1
        r['topology'] = metrics(parse(Path(d['paths']['truth']).read_text()), parse(path.read_text()))
        if r['repetition'] == 0:
            taxa = dendropy.TaxonNamespace()
            opts = dict(schema='newick', taxon_namespace=taxa, preserve_underscores=True, rooting='force-unrooted')
            truth, estimate = [dendropy.Tree.get(path=p, **opts) for p in (d['paths']['truth'], str(path))]
            if treecompare.symmetric_difference(truth, estimate) != r['topology']['unrooted_rf']:
                raise ValueError('Independent unrooted RF mismatch')
            extra['independent_RF'] += 1
    f.dump(base / 'parsed.json', parsed)
    statuses = {m: {s: sum(r['method']==m and r['status']==s for r in parsed) for s in STATUSES} for m in METHODS}
    f.dump(base / 'verification.json', dict(status='passed', collected=collected, checks=dict(extra), independent_max_abs_error=maximum, verifier_amendment=amendment,
        repeated_native_state_comparisons=compared, rows=len(parsed), by_method=statuses,
        reused_measured_rows=sum(r['reused'] for r in rows), fresh_measured_rows=sum(not r['reused'] for r in rows), verified_at=stamp()))
    print(json.dumps(dict(status='passed', statuses=statuses, checks=dict(extra), maximum=maximum)), flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('phase', choices=('register', 'run', 'verify'))
    p.add_argument('--directory', type=Path, required=True)
    p.add_argument('--source', type=Path, default=DEFAULT_SOURCE)
    p.add_argument('--aioi', type=Path)
    args = p.parse_args(); base = args.directory.resolve()
    if args.phase == 'register':
        register(base, args.source.resolve(), args.aioi.resolve())
    elif args.phase == 'run':
        run(base)
    else:
        verify(base)
