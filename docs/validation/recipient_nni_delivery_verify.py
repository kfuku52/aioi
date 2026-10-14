"""Independent preservation, raw aggregate, denominator and table checks.

Run only after all serial measurements. The primary source snapshot is immutable;
the two supplementary benchmark/report corrections have their own freeze.
"""
import collections
import copy
import hashlib
import json
import math
import re
import statistics
import tarfile
import zipfile
from pathlib import Path
import jsonschema

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'benchmarks/results/recipient-nni-heldout'
FOLLOW = ROOT / 'benchmarks/results/recipient-nni-followup'
FAIR = ROOT / 'benchmarks/results/fair-recipient-nni-fresh'
V = ROOT / 'docs/validation'
checks = collections.Counter()


def read(path):
    return json.loads(path.read_text())


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def close(a, b):
    assert math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-12), (a, b)


def table(path, label):
    line = next(line for line in path.read_text().splitlines()
                if line.startswith('| ' + label + ' |'))
    return [cell.strip() for cell in line.strip('|').split('|')]


primary, follow = read(BASE / 'protocol.json'), read(FOLLOW / 'protocol.json')
amendment = read(FOLLOW / 'amendment.json')
assert amendment['primary_protocol_sha256'] == sha(BASE / 'protocol.json')
assert amendment['primary_snapshot_sha256'] == sha(BASE / 'source-snapshot.tar.gz')
excluded = amendment['excluded_isolation_binary']
assert sha(ROOT / excluded['path']) == excluded['sha256']
assert set(amendment['source_changes']) == {
    'benchmarks/nni_stream.cpp', 'benchmarks/generax/fair_compare.py'}
for name, change in amendment['source_changes'].items():
    assert primary['source_sha256'][name] == change['before']
    assert follow['source_sha256'][name] == change['after'] == sha(ROOT / name)
    checks['declared_benchmark_only_corrections'] += 1
for protocol, base in [(primary, BASE), (follow, FOLLOW)]:
    for kind in ['source_sha256', 'binary_sha256', 'original_sha256']:
        for name, expected in protocol[kind].items():
            if protocol is primary and name in amendment['source_changes']:
                continue
            assert sha(ROOT / name) == expected, name
            checks[base.name + ':' + kind] += 1
    with tarfile.open(base / 'source-snapshot.tar.gz') as archive:
        for member in archive.getmembers():
            if member.isfile():
                actual = hashlib.sha256(archive.extractfile(member).read()).hexdigest()
                assert actual == protocol['source_sha256'][member.name]
                checks[base.name + ':snapshot_members'] += 1
for name, expected in read(BASE / 'input-sha256.json').items():
    assert sha(BASE / name) == expected, name
    checks['primary_inputs'] += 1
assert read(FOLLOW / 'input-sha256.json') == read(BASE / 'input-sha256.json')
original = ROOT / 'aioi_codex_spec_v0.3.0'
for name, expected in read(original / 'manifest_sha256.json')['files'].items():
    assert sha(original / name) == expected
    checks['original_manifest'] += 1
with zipfile.ZipFile(ROOT / 'aioi_codex_spec_v0.3.0.zip') as archive:
    for name in archive.namelist():
        if not name.endswith('/'):
            path = original / Path(name).relative_to('aioi_codex_spec_v0.3.0')
            assert archive.read(name) == path.read_bytes()
            checks['original_zip_members'] += 1
for study, filename in [
    ('root-stream-heldout', 'preservation-sha256.json'),
    ('root-stream-heldout', 'five-cache-sha256.json'),
    ('solver-layout-heldout', 'preservation-sha256.json'),
    ('final-aggregation-heldout', 'preservation-sha256.json'),
    ('lu-batch-heldout', 'preservation-sha256.json'),
    ('directional-root-heldout', 'preservation-sha256.json'),
    ('recipient-nni-heldout', 'preservation-sha256.json')]:
    for name, expected in read(ROOT / 'benchmarks/results' / study / filename).items():
        assert sha(ROOT / name) == expected, name
        checks[study + ':' + filename] += 1

analysis = read(BASE / 'analysis.json')
work = read(BASE / 'equal-work-results.json')
assert len(work) == 208
assert dict(collections.Counter(r['status'] for r in work)) == analysis['work_statuses']
pairs = collections.defaultdict(dict)
for row in work:
    pairs[row['dataset']][row['method']] = row
ratios, family_logs, score_deltas = [], collections.defaultdict(list), []
for pair in pairs.values():
    old, new = [pair[method] for method in ['baseline', 'fast']]
    assert old['total_counted'] == new['total_counted'] <= 60000
    assert old['eta'] == new['eta'] and old['metrics'] == new['metrics']
    raw = [read(Path(row['folder']) / 'aioi.run.json') for row in [old, new]]
    fields = ['model', 'search', 'outputs', 'seed_diagnostics', 'dtlx_initialization',
              'parameter_diagnostics', 'local_msc', 'msc_eta']
    states = [copy.deepcopy({key: value[key] for key in fields}) for value in raw]
    for state in states:
        if state['parameter_diagnostics'] is not None:
            state['parameter_diagnostics'].pop('DTL_rate_cache_peak_accounted_bytes', None)
    assert states[0] == states[1]
    delta = max(abs(raw[0]['scores'][key] - raw[1]['scores'][key])
                for key in raw[0]['scores']
                if isinstance(raw[0]['scores'][key], (int, float)))
    assert delta <= 1e-7
    score_deltas.append(delta)
    for suffix in ['gene_tree.nwk', 'search.jsonl']:
        assert (Path(old['folder']) / ('aioi.' + suffix)).read_bytes() == \
            (Path(new['folder']) / ('aioi.' + suffix)).read_bytes()
    ratio = new['wall_seconds'] / old['wall_seconds']
    ratios.append(ratio)
    family_logs[old['family']].append(math.log(ratio))
    checks['exact_states_tree_trace_and_matched_actual_counts'] += 1
close(statistics.median(ratios), analysis['work_median_ratio'])
close(math.exp(statistics.mean(statistics.mean(rows) for rows in family_logs.values())),
      analysis['work_family_ratio']['mean'])
assert max(score_deltas) == analysis['maximum_score_difference']
walls = read(BASE / 'equal-time-results.json')
assert len(walls) == 416
report = ROOT / 'docs/dtlx_recipient_nni.md'
for label, field in [('η MAE（12 known-η families）', 'eta'),
                     ('正規化unrooted RF（16 families）', 'rf'),
                     ('全portfolio peak RSS MiB', 'rss'), ('wall秒', 'seconds')]:
    cells = table(report, label)
    for method, column in [('baseline', 1), ('fast', 2)]:
        family = collections.defaultdict(list)
        for row in walls:
            if row['method'] != method:
                continue
            assert row['status'] == 'returned' and row['memory_complete']
            assert row['overrun_seconds'] == 0
            value = row['eta_absolute_error'] if field == 'eta' else \
                row['metrics']['unrooted_rf_normalized'] if field == 'rf' else \
                row['process_peak_rss_bytes'] / 2**20 if field == 'rss' else row['wall_seconds']
            if value is not None:
                family[row['family']].append(value)
        value = statistics.mean(statistics.mean(rows) for rows in family.values())
        close(value, analysis['wall_family_means'][method][field])
        assert cells[column] == f'{value:.6f}'
        checks['independent_wall_family_means_and_table_cells'] += 1
returns = read(BASE / 'return-results.json')
assert len(returns) == 20
cases = {row['id']: row for row in read(BASE / 'return-cases.json')}
schema = read(ROOT / 'schemas/run.schema.json')
for row in returns:
    case = cases[row['case']]
    folder, data = Path(row['folder']), Path(case['directory'])
    argv = read(folder / 'command.json')
    expected_binary = primary['engines'][row['method']]['path']
    assert argv[0] == expected_binary
    assert argv[1] == ('evaluate' if row['mode'] == 'evaluate' else 'infer')
    for option, expected in [('--species-tree', str(data/'species.nwk')),
                             ('--gene-tree', str(data/'gene.nwk')),
                             ('--alignment', str(data/'alignment.fasta')),
                             ('--mapping', str(data/'mapping.tsv')),
                             ('--species-quality', str(data/'quality.tsv')),
                             ('--datatype', 'dna'), ('--model', 'JC'),
                             ('--reconciliation', 'DTLX'), ('--threads', '1'),
                             ('--root-support', 'off')]:
        assert argv[argv.index(option) + 1] == expected
    if row['mode'] in ['root-prefix', 'root-full']:
        assert argv[argv.index('--max-evaluations') + 1] == \
            ('32' if row['mode'] == 'root-prefix' else '1998')
        assert argv[argv.index('--branch-optimization') + 1] == 'off'
        assert argv[argv.index('--x-rate') + 1] == 'fixed:0.3'
    rss = re.search(r'([0-9]+)\s+maximum resident set size',
                    (folder/'stderr.log').read_text())
    assert rss and int(rss[1]) == row['process_peak_rss_bytes']
    assert not row['resource_fallback']
    checks['return_commands_and_exact_RSS'] += 1
    if row['returned_verified']:
        value = read(folder / 'aioi.run.json')
        jsonschema.validate(value, schema)
        assert row['exit_code'] in [0, 6] and row['finished_before_deadline']
        assert value['scores']['feasible'] and value['search']['final_verification_evaluations'] == 1
        count = value['search']['evaluations'] + 1 + \
            (value['parameter_diagnostics'] or {}).get('diagnostic_evaluations', 0)
        assert count == row['total_counted']
        if row['mode'] == 'root-full':
            assert count == 1999 and value['search']['root_candidates'] == 1997
        checks['returned_large_schema_and_counts'] += 1
for case in {c['directory'] for c in cases.values()}:
    mapping = [line.split() for line in (Path(case)/'mapping.tsv').read_text().splitlines()[1:]]
    assert len(mapping) == 1000
    assert {gene: species for gene, species in mapping} == \
        {f'g{i}': f'S{(i*7)%1000}' for i in range(1000)}
    checks['independent_modulo7_mappings'] += 1
for mode, methods in read(BASE / 'return-analysis.json')['panels'].items():
    cells = table(report, mode)
    for method, column in [('baseline', 1), ('fast', 2)]:
        rows = [r for r in returns if r['method'] == method and r['mode'] == mode]
        expected = methods[method]
        assert len(rows) == expected['total']
        assert sum(r['returned_verified'] for r in rows) == expected['returned']
        for status in ['success', 'partial', 'timeout', 'failed']:
            assert sum(r['status'] == status for r in rows) == expected[status]
        assert cells[column] == f"{expected['returned']}/{expected['total']}"
        checks['return_denominators_and_table_cells'] += 1
five = read(FAIR / 'summary.json')
rows = read(FAIR / 'results.json')
cached_rows = read(ROOT / 'benchmarks/results/fair-recipient-nni-cache-check/results.json')
assert len(cached_rows) == len(rows) and all(row['reused'] for row in cached_rows)
for measured, cached in zip(rows, cached_rows):
    for field in ['key', 'status', 'metrics', 'wall_seconds', 'process_peak_rss_bytes', 'provenance']:
        assert measured[field] == cached[field]
    checks['exact_cache_rereads_no_inference'] += 1
assert len(rows) == 112 * 5 * 3
assert five['datasets'] == 112 and five['families'] == 20
for method in five['methods']:
    cells = table(ROOT / 'docs/five_method_comparison.md', method['method'])
    statuses = method['statuses']
    assert cells[1] == f"{statuses.get('success', 0)} / {statuses.get('partial', 0)} / {method['runs'] - statuses.get('success', 0) - statuses.get('partial', 0)}"
    for column, value in [(3, method['unrooted_rf_normalized']),
                          (4, method['quartet_error']), (5, method['wall_seconds']),
                          (6, method['process_peak_rss_bytes'] / 2**20)]:
        assert cells[column] == f'{value:.4f}'
    assert cells[7] == ('—' if method['eta_absolute_error'] is None else
                        f"{method['eta_absolute_error']:.4f}")
    checks['five_method_primary_table_rows'] += 1
for case in read(BASE / 'scales.json'):
    label = f"{case['species']} / {case['genes']} / {case['shape']}"
    cells = table(report, label)
    group = {r['method']: r for r in read(BASE/'scale-results.json') if r['case'] == case['id']}
    old, new = [group[method] for method in ['baseline', 'fast']]
    assert cells[1:7] == [old['status'], new['status'],
                          f"{old['wall_seconds']:.6f}", f"{new['wall_seconds']:.6f}",
                          f"{old['process_peak_rss_bytes']/2**20:.3f}",
                          f"{new['process_peak_rss_bytes']/2**20:.3f}"]
    checks['scale_table_rows'] += 1
kernels = read(BASE / 'kernel-results.json')
for ns, ng in [(50,100),(100,100),(500,100),(1000,100),(50,1000),(1000,1000)]:
    cells = table(report, f'{ns} / {ng}')
    groups = [[r for r in kernels if r['species']==ns and r['genes']==ng
               and r['method']==method and not r['warmup']] for method in ['baseline','fast']]
    elapsed = [statistics.median(r['kernel']['setup_seconds']+r['kernel']['score_seconds'] for r in group)
               for group in groups]
    rss = [statistics.median(r['process_peak_rss_bytes']/2**20 for r in group) for group in groups]
    assert cells[1:5] == [f'{value:.6f}' for value in elapsed] + [f'{value:.3f}' for value in rss]
    checks['kernel_table_rows'] += 1
for name, expected in [('recipient-nni-release-tests.log', '0 tests failed out of 34'),
                       ('recipient-nni-sanitize-tests.log', '0 tests failed out of 21')]:
    assert expected in (V / name).read_text()
    checks['inherited_test_logs'] += 1
for mode in ['prefix', 'all']:
    pair = [r for r in read(FOLLOW / 'nni-results.json') if r['mode'] == mode]
    assert len(pair) == 2 and all(r['exit_code'] == 0 for r in pair)
    assert pair[0]['kernel']['checksum'] == pair[1]['kernel']['checksum']
    assert pair[0]['kernel']['visited'] == pair[1]['kernel']['visited'] == (1 if mode == 'prefix' else 1996)
    cells = table(report, mode)
    assert cells[1:3] == [f"{statistics.median(r['kernel']['samples_seconds']):.6f}" for r in pair]
    assert cells[3:5] == [f"{r['process_peak_rss_bytes']/2**20:.3f}" for r in pair]
    checks['corrected_nni_isolation_pairs'] += 1
documents = ['dtlx_recipient_nni.md', 'five_method_comparison.md', 'implementation_status.md']
out = dict(status='verified', checks=dict(checks), maximum_score_difference=max(score_deltas),
           docs_sha256={name: sha(ROOT / 'docs' / name) for name in documents},
           helper_sha256=sha(Path(__file__)))
(V / 'recipient-nni-delivery-verification.json').write_text(json.dumps(out, indent=2) + '\n')
print(json.dumps(out))
