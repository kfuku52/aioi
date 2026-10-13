"""Read-only delivery audit of frozen artifacts, raw aggregates and Markdown tables.

Uses only the standard library; it does not rerun inference or rewrite a study.
Completed numerical/RF audits and fresh sanitizer evidence are recorded separately.
"""
import collections
import copy
import hashlib
import json
import math
import statistics
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'benchmarks/results/lu-batch-heldout'
VALIDATION = ROOT / 'docs/validation'
checks = collections.Counter()


def read(path):
    return json.loads(path.read_text())


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def equal_number(actual, expected):
    assert math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12), (actual, expected)


def inventory(path, counter):
    values = read(path)
    for name, expected in values.items():
        assert sha(ROOT / name) == expected, name
    checks[counter] = len(values)


protocol = read(BASE / 'protocol.json')
for kind in ['source_sha256', 'binary_sha256', 'original_sha256']:
    for name, expected in protocol[kind].items():
        assert sha(ROOT / name) == expected, name
    checks[kind] = len(protocol[kind])
for name, expected in read(BASE / 'input-sha256.json').items():
    assert sha(BASE / name) == expected, name
    checks['input_sha256'] += 1
with tarfile.open(BASE / 'source-snapshot.tar.gz') as archive:
    for member in archive.getmembers():
        if member.isfile():
            assert hashlib.sha256(archive.extractfile(member).read()).hexdigest() == protocol['source_sha256'][member.name]
            checks['source_snapshot_members'] += 1
original = ROOT / 'aioi_codex_spec_v0.3.0'
for name, expected in read(original / 'manifest_sha256.json')['files'].items():
    assert sha(original / name) == expected, name
    checks['original_manifest_files'] += 1
with zipfile.ZipFile(ROOT / 'aioi_codex_spec_v0.3.0.zip') as archive:
    for name in archive.namelist():
        if not name.endswith('/'):
            assert archive.read(name) == (original / Path(name).relative_to('aioi_codex_spec_v0.3.0')).read_bytes()
            checks['original_zip_members'] += 1
for study, name, counter in [
    ('root-stream-heldout', 'preservation-sha256.json', 'prior_root_inventory'),
    ('root-stream-heldout', 'five-cache-sha256.json', 'prior_five_cache_inventory'),
    ('solver-layout-heldout', 'preservation-sha256.json', 'prior_solver_inventory'),
    ('final-aggregation-heldout', 'preservation-sha256.json', 'prior_positive_inventory'),
    ('lu-batch-heldout', 'preservation-sha256.json', 'new_study_inventory'),
]:
    inventory(ROOT / 'benchmarks/results' / study / name, counter)

analysis = read(BASE / 'analysis.json')
work = read(BASE / 'equal-work-results.json')
assert len(work) == 208
assert dict(collections.Counter(row['status'] for row in work)) == analysis['work_statuses']
pairs = collections.defaultdict(dict)
for row in work:
    pairs[row['dataset']][row['method']] = row
assert len(pairs) == 104
ratios = []
families = collections.defaultdict(list)
maximum_score_difference = 0
fields = ['model', 'search', 'outputs', 'seed_diagnostics', 'dtlx_initialization', 'parameter_diagnostics', 'local_msc', 'msc_eta']
for pair in pairs.values():
    old, new = [pair[method] for method in ['baseline', 'batch']]
    assert old['total_counted'] == new['total_counted'] <= 60000
    assert old['eta'] == new['eta'] and old['metrics'] == new['metrics']
    raw = [read(Path(row['folder']) / 'aioi.run.json') for row in [old, new]]
    state = [copy.deepcopy({key: record[key] for key in fields}) for record in raw]
    for record in state:
        if record['parameter_diagnostics'] is not None:
            record['parameter_diagnostics'].pop('DTL_rate_cache_peak_accounted_bytes', None)
    assert state[0] == state[1]
    assert raw[1]['solver']['final_reconciliation_verifier'] == 'fresh_uncached_batched_dense_LU8_positive_sibling_subtree_sums'
    assert raw[0]['scores'].keys() == raw[1]['scores'].keys()
    for key in raw[0]['scores']:
        left, right = raw[0]['scores'][key], raw[1]['scores'][key]
        if isinstance(left, (int, float)) and not isinstance(left, bool):
            assert math.isfinite(left) and math.isfinite(right) and abs(left - right) <= 1e-7
            maximum_score_difference = max(maximum_score_difference, abs(left - right))
        else:
            assert left == right
    for suffix in ['gene_tree.nwk', 'search.jsonl']:
        assert (Path(old['folder']) / ('aioi.' + suffix)).read_bytes() == (Path(new['folder']) / ('aioi.' + suffix)).read_bytes()
    ratio = new['wall_seconds'] / old['wall_seconds']
    ratios.append(ratio)
    families[old['family']].append(math.log(ratio))
    checks['work_states_tree_trace_count_pairs'] += 1
equal_number(statistics.median(ratios), analysis['work_median_ratio'])
equal_number(math.exp(statistics.mean(statistics.mean(rows) for rows in families.values())), analysis['work_family_ratio']['mean'])
assert maximum_score_difference == read(VALIDATION / 'lu-batch-score-agreement.json')['max_absolute_difference']

walls = read(BASE / 'equal-time-results.json')
assert len(walls) == 416
selected_statuses = collections.Counter()
child_statuses = collections.Counter()
for row in walls:
    assert row['status'] == 'returned' and row['memory_complete'] and row['overrun_seconds'] == 0
    selected_statuses[read(Path(row['selected_folder']) / 'aioi.run.json')['status']] += 1
    child_statuses.update(child['status'] for child in row['attempts'])
    checks['wall_portfolios'] += 1
for method in ['baseline', 'batch']:
    for field in ['rf', 'eta', 'rss', 'seconds']:
        grouped = collections.defaultdict(list)
        for row in walls:
            if row['method'] != method:
                continue
            value = row['metrics']['unrooted_rf_normalized'] if field == 'rf' else row['eta_absolute_error'] if field == 'eta' else row['process_peak_rss_bytes'] / 2**20 if field == 'rss' else row['wall_seconds']
            if value is not None:
                grouped[row['family']].append(value)
        equal_number(statistics.mean(statistics.mean(values) for values in grouped.values()), analysis['wall_family_means'][method][field])
        checks['independent_wall_family_means'] += 1
returns = read(BASE / 'return-results.json')
assert len(returns) == 14
panels = read(BASE / 'return-analysis.json')['panels']
for mode, methods in panels.items():
    for method, expected in methods.items():
        rows = [row for row in returns if row['mode'] == mode and row['method'] == method]
        assert len(rows) == expected['total']
        assert sum(row['returned_verified'] for row in rows) == expected['returned']
        for status in ['success', 'partial', 'timeout', 'failed']:
            assert sum(row['status'] == status for row in rows) == expected[status]
        checks['independent_return_denominators'] += 1

five = read(VALIDATION / 'lu-batch-five-summary.json')
table = (ROOT / 'docs/five_method_comparison.md').read_text()
for method in five['methods']:
    row = next(line for line in table.splitlines() if line.startswith('| ' + method['method'] + ' |'))
    cells = [cell.strip() for cell in row.strip('|').split('|')]
    statuses = method['statuses']
    assert cells[1] == f"{statuses.get('success', 0)} / {statuses.get('partial', 0)} / {method['runs'] - statuses.get('success', 0) - statuses.get('partial', 0)}"
    for index, value in [(3, method['unrooted_rf_normalized']), (4, method['quartet_error']), (5, method['wall_seconds']), (6, method['process_peak_rss_bytes'] / 2**20)]:
        assert cells[index] == f'{value:.4f}', (method['method'], index)
    assert cells[7] == ('—' if method['eta_absolute_error'] is None else f"{method['eta_absolute_error']:.4f}")
    checks['five_method_markdown_rows'] += 1

report = (ROOT / 'docs/dtlx_lu_batch.md').read_text()
report_rows = [[cell.strip() for cell in line.strip('|').split('|')]
               for line in report.splitlines() if line.startswith('| ')]
for row in analysis['scales']:
    parts = row['case'].split('-')
    label = parts[0][1:] + '／' + parts[1][1:] + ' ' + parts[2]
    cells = next(cells for cells in report_rows if cells[0] == label)
    old, new = [row['rows'][method] for method in ['baseline', 'batch']]
    assert cells[1:5] == [f"{old['wall_seconds']:.6f}", f"{new['wall_seconds']:.6f}",
                          f"{old['process_peak_rss_bytes'] / 2**20:.3f}", f"{new['process_peak_rss_bytes'] / 2**20:.3f}"]
    checks['scale_markdown_rows'] += 1
kernels = read(BASE / 'kernel-results.json')
for case in sorted({row['case'] for row in kernels}):
    parts = case.split('-')
    cells = next(cells for cells in report_rows if cells[0] == parts[0][1:] + '／' + parts[1][1:])
    expected = [statistics.median(row['kernel']['setup_seconds'] + row['kernel']['score_seconds']
                                 for row in kernels if row['case'] == case and row['method'] == method and not row['warmup'])
                for method in ['baseline', 'batch']]
    assert cells[1:3] == [f'{value:.6f}' for value in expected]
    checks['kernel_markdown_rows'] += 1
for label, field in [('η MAE（12 known-η families）', 'eta'), ('正規化unrooted RF（16 families）', 'rf'),
                     ('全portfolio peak RSS MiB', 'rss'), ('wall秒', 'seconds')]:
    cells = next(cells for cells in report_rows if cells[0] == label)
    assert cells[1:3] == [f"{analysis['wall_family_means'][method][field]:.6f}" for method in ['baseline', 'batch']]
    checks['wall_markdown_rows'] += 1
assert '100% tests passed, 0 tests failed out of 32' in (VALIDATION / 'lu-batch-ctest-final.log').read_text()
assert '100% tests passed, 0 tests failed out of 19' in (VALIDATION / 'lu-batch-sanitize-ctest.log').read_text()
result = dict(status='verified', verified_on='2026-10-14 JST', checks=dict(checks), maximum_score_difference=maximum_score_difference,
              work_statuses=dict(collections.Counter(row['status'] for row in work)), selected_wall_statuses=dict(selected_statuses),
              wall_child_statuses=dict(child_statuses), new_inference=0,
              docs_sha256={name: sha(ROOT / 'docs' / name) for name in ['dtlx_lu_batch.md', 'five_method_comparison.md', 'implementation_status.md']},
              limits='Fresh Release/reference32/32 and ASan/UBSan19/19. Numerical/RF/return and five-method audits are separately recorded. Read-only hash and raw-aggregate/table recovery checks are not a new timing study or independent new inference cohort.')
(VALIDATION / 'lu-batch-delivery-verification.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
