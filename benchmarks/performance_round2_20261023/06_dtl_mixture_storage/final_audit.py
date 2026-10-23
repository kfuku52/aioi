#!/usr/bin/env python3
"""Recheck saved P06 evidence/inventories without rebuilding or rerunning timings."""
from pathlib import Path
import copy
import datetime
import difflib
import hashlib
import json
import math
import os
import re
import statistics
import sys
import traceback

assert os.environ.get('AIOI_ROUND2_LOCK_HELD') == '1', 'use run_serial.py'
ROOT = Path(__file__).resolve().parents[3]
OWN = Path(__file__).resolve().parent
OUT = ROOT / 'benchmarks/results/performance-round2-20261023/06_dtl_mixture_storage'
SNAP = ROOT / 'benchmarks/results/performance-round2-20261023/baseline-source'
assert not (OUT / 'final-audit.json').exists(), 'preserve the prior final audit'
checks = []
inventory = {}
result = dict(status='running', started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
              command=[sys.executable, *sys.argv], script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
def sha(path):
    path = Path(path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    inventory[str(path.relative_to(ROOT))] = dict(sha256=digest, size=path.stat().st_size)
    return digest
def read(path):
    path = Path(path)
    sha(path)
    return json.loads(path.read_text())
def check(okay, message):
    if not okay:
        raise AssertionError(message)
    checks.append(message)
def hashes(mapping, label):
    for name, expected in mapping.items():
        check(sha(ROOT / name) == expected, label + ': ' + name)
def cleaned(record):
    record = copy.deepcopy(record)
    for key in ['runtime', 'arguments', 'outputs', 'local_msc_profile_seconds', 'git_commit']:
        record.pop(key, None)
    return record
def pair_panel(raw_file, summaries, expected_cells):
    rows = read(OUT / raw_file)
    check(len(rows) == expected_cells * 16, raw_file + ' complete process denominator')
    check(all(row['status'] == 'success' and row['exit_code'] == 0 for row in rows), raw_file + ' all exits successful')
    check(all(row['allocations'] == 0 for row in rows), raw_file + ' allocation counter disabled during timings')
    for summary in summaries:
        cell = summary['cell']
        selected = [row for row in rows if row.get('cell', 'large_cold') == cell]
        ratios = []
        for rep in range(-1, 7):
            pair = {row['mode']: row for row in selected if row['rep'] == rep}
            check(set(pair) == {'baseline', 'candidate'}, raw_file + f' {cell} rep {rep} complete pair')
            check(all(pair['baseline'][key] == pair['candidate'][key] for key in
                      ['hash', 'calls', 'joins', 'subtree_hits', 'raw_hits']), raw_file + f' {cell} rep {rep} exact output/work')
            if rep >= 0:
                ratios.append(pair['candidate']['kernel_seconds'] / pair['baseline']['kernel_seconds'])
        check(ratios == summary['paired_kernel_ratios'], raw_file + ' raw paired ratios match ' + cell)
        check(statistics.median(ratios) == summary['median_paired_kernel_ratio'], raw_file + ' median matches ' + cell)
        check(summary['equivalent'] and summary['successful_pairs'] == 7 and statistics.median(ratios) <= 1.03,
              raw_file + ' registered gates pass ' + cell)
    return rows

try:
    first_hashes = read(OUT / 'first-hashes.json')
    hashes(first_hashes, 'first-series byte preservation')
    continuation = read(OUT / 'continuation-manifest.json')
    check(continuation['status'] == 'passed_proposal_gates_pending_parent_integration', 'continuation terminal status')
    check(len(continuation['stages']) == 4 and all(row['status'] == 'success' and row['exit_code'] == 0 for row in continuation['stages']),
          'all four continuation stages successful')
    hashes(continuation['script_hashes'], 'continuation scripts unchanged')
    hashes(read(OUT / 'large-cold-hashes.json'), 'additional control source/binary provenance')
    cli_manifest = read(OUT / 'cli-manifest.json')
    hashes(cli_manifest['hashes'], 'actual CLI source/binary/input provenance')
    first = read(OUT / 'first-summary.json')
    confirmation = read(OUT / 'confirmation-summary.json')
    first_rows = pair_panel('first-raw.json', first['cells'], 7)
    confirmation_rows = pair_panel('confirmation-raw.json', confirmation['cells'], 7)
    duration = read(OUT / 'confirmation-manifest.json')
    expected_multipliers = {cell['cell']: max(1, math.ceil(1 / cell['baseline']['kernel_seconds'])) for cell in first['cells']}
    check(duration['multipliers'] == expected_multipliers, 'original seven baseline-only duration multipliers')
    check(duration['first_series_hashes'] == first_hashes, 'confirmation retained first-series manifest')
    for row in confirmation_rows:
        check(row['multiplier'] == expected_multipliers[row['cell']], 'original confirmation fixed multiplier ' + row['cell'])
    cold_first = read(OUT / 'large-cold-first-summary.json')
    cold_confirmation = read(OUT / 'large-cold-confirmation-summary.json')
    cold_first_rows = pair_panel('large-cold-first-raw.json', [cold_first], 1)
    cold_confirmation_rows = pair_panel('large-cold-confirmation-raw.json', [cold_confirmation], 1)
    cold_duration = read(OUT / 'large-cold-confirmation-registration.json')
    check(cold_duration['multiplier'] == max(1, math.ceil(1 / cold_first['baseline']['kernel_seconds'])),
          'additional cold control baseline-only duration multiplier')
    for row in cold_first_rows + cold_confirmation_rows:
        check(row['subtree_hits'] == row['raw_hits'] == 0 and row['joins'] == row['calls'] * 631,
              'additional control cold traversal/work every call')
    allocations = read(OUT / 'large-cold-allocations.json')
    check(allocations['baseline']['allocations'] - allocations['candidate']['allocations'] == 1016,
          'additional cold control removes two allocations per uncached internal node')
    check(allocations['baseline']['hash'] == allocations['candidate']['hash'], 'additional control allocation probe exact hash')
    first_commands = read(OUT / 'first-commands.json')
    audits = {row['name']: row for row in first_commands if row['name'] in ['baseline-verify', 'candidate-verify']}
    check(audits['baseline-verify']['stdout'] == audits['candidate-verify']['stdout'], 'full original baseline/candidate exact trace')
    exact_trace = audits['candidate-verify']['stdout']
    san = read(OUT / 'sanitizer-full-manifest.json')
    check(san['all_core_and_beagle_instrumented'] and all(row['status'] == 'success' and row['exit_code'] == 0 for row in san['commands']),
          'consistent sanitizer commands all passed')
    check(san['environment'] == {'ASAN_OPTIONS':'detect_container_overflow=1:halt_on_error=1',
          'UBSAN_OPTIONS':'halt_on_error=1:print_stacktrace=1'}, 'sanitizer errors halt; container checks retained')
    for target in ['aioi_core', 'aioi_beagle', 'aioi_beagle_cpu']:
        flags = OUT / 'sanitizer-full-build/CMakeFiles' / (target + '.dir') / 'flags.make'
        sha(flags)
        check('-fsanitize=address,undefined' in flags.read_text() and '-fno-omit-frame-pointer' in flags.read_text(),
              'full instrumentation ' + target)
    san_trace = OUT / 'sanitizer-full-verify.log'
    sha(san_trace)
    check(json.loads(san_trace.read_text().splitlines()[-1])['status'] == 'passed', 'full sanitizer custom matrix passed')
    result['sanitizer_trace_equals_release'] = san_trace.read_text() == exact_trace
    result['sanitizer_trace_sha256'] = hashlib.sha256(san_trace.read_bytes()).hexdigest()
    for mode in ['baseline', 'candidate']:
        row = next(row for row in first_commands if row['name'] == mode + '-failure-audit')
        parsed = [json.loads(line) for line in row['stdout'].splitlines()]
        check(row['status'] == 'success' and all(p['cold_allocations'] == p['bad_alloc_recoveries'] for p in parsed),
              'Release fault recovery ' + mode)
    san_failure = OUT / 'sanitizer-full-failure.log'
    sha(san_failure)
    check(san_failure.read_text() == next(row['stdout'] for row in first_commands if row['name'] == 'candidate-failure-audit'),
          'sanitizer complete candidate fault recovery matches Release')
    for name in ['verify', 'failure', 'large-cold', 'ctest']:
        log = OUT / ('sanitizer-full-' + name + '.log')
        sha(log)
        check(not re.search(r'ERROR: AddressSanitizer|runtime error:|UndefinedBehaviorSanitizer:', log.read_text()),
              'no sanitizer diagnostic ' + name)
    check('100% tests passed, 0 tests failed out of 5' in (OUT / 'sanitizer-full-ctest.log').read_text(), 'five affected native sanitizer tests passed')
    original_files = {str(path.relative_to(SNAP)): sha(path) for path in SNAP.rglob('*') if path.is_file()}
    san_source = OUT / 'sanitizer-full-source'
    san_files = {str(path.relative_to(san_source)): sha(path) for path in san_source.rglob('*') if path.is_file()}
    changed = sorted(name for name in set(original_files) | set(san_files) if original_files.get(name) != san_files.get(name))
    check(changed == ['CMakeLists.txt', 'src/reconciliation/undated.cpp'], 'isolated sanitizer source scope exactly test registration and P06')
    baseline_text = (SNAP / 'src/reconciliation/undated.cpp').read_text()
    candidate_text = (OUT / 'candidate-source/src/reconciliation/undated.cpp').read_text()
    patch = ''.join(difflib.unified_diff(baseline_text.splitlines(True), candidate_text.splitlines(True),
        fromfile='a/src/reconciliation/undated.cpp', tofile='b/src/reconciliation/undated.cpp'))
    check(patch == (OWN / 'production.patch').read_text(), 'production patch exactly matches verified isolated source')
    check((san_source / 'src/reconciliation/undated.cpp').read_text() == candidate_text, 'sanitizer uses verified candidate source')
    check((san_source / 'CMakeLists.txt').read_text().startswith((SNAP / 'CMakeLists.txt').read_text()), 'sanitizer CMake preserves frozen core/BEAGLE rules')
    cli_rows = read(OUT / 'cli-raw.json')
    cli_summaries = read(OUT / 'cli-results.json')
    check(len(cli_rows) == 48 and all(row['status'] == 'success' and row['exit_code'] == 0 and
        row['finished_before_deadline'] and not row['resource_fallback'] for row in cli_rows), '48 actual CLI processes complete with genuine resource measurements')
    expected_names = {'aioi.diagnostics.json', 'aioi.gene_tree.nwk', 'aioi.run.json', 'aioi.search.jsonl',
                      'aioi.species_quality.used.tsv', 'command.json', 'stderr.log', 'stdout.log'}
    for row in cli_rows:
        folder = Path(row['folder'])
        check({path.name for path in folder.iterdir() if path.is_file()} == expected_names, 'actual CLI complete output inventory ' + folder.name)
        for path in folder.iterdir():
            if path.is_file():
                sha(path)
        command = read(folder / 'command.json')
        check(command[0] == str(ROOT / ('benchmarks/results/performance-round2-20261023/baseline-build/aioi' if row['mode'] == 'baseline'
            else 'benchmarks/results/performance-round2-20261023/06_dtl_mixture_storage/build/candidate-aioi')), 'actual CLI binary command ' + folder.name)
        record = read(folder / 'aioi.run.json')
        check(record['status'] == 'success' and record['exit_code'] == 0 and record['model']['reconciliation'] == row['model'], 'CLI success and model scope ' + folder.name)
        check(record['model']['dtl_parameters']['duplication'] == .02 and record['model']['dtl_parameters']['loss'] == .3 and
              record['model']['dtl_parameters']['transfer'] == (0 if row['model'] == 'DL' else .01), 'CLI requested fixed rates ' + folder.name)
        check(record['model']['eta'] == (.37 if row['model'] == 'DTLX' else None), 'CLI requested eta scope ' + folder.name)
    for summary in cli_summaries:
        model = summary['model']
        ratios = []
        for rep in range(-1, 7):
            pair = {row['mode']: row for row in cli_rows if row['model'] == model and row['rep'] == rep}
            check(set(pair) == {'baseline', 'candidate'}, f'CLI {model} rep {rep} complete pair')
            folders = [Path(pair[mode]['folder']) for mode in ['baseline', 'candidate']]
            for name in ['aioi.run.json', 'aioi.diagnostics.json']:
                check(cleaned(read(folders[0] / name)) == cleaned(read(folders[1] / name)), f'CLI {model} rep {rep} exact science {name}')
            for name in ['aioi.gene_tree.nwk', 'aioi.search.jsonl', 'aioi.species_quality.used.tsv']:
                check((folders[0] / name).read_bytes() == (folders[1] / name).read_bytes(), f'CLI {model} rep {rep} exact {name}')
            if rep >= 0:
                ratios.append(pair['candidate']['wall_seconds'] / pair['baseline']['wall_seconds'])
        check(ratios == summary['paired_wall_ratios'] and statistics.median(ratios) == summary['median_paired_wall_ratio'] <= 1.03,
              'CLI exact raw wall ratio/regression gate ' + model)
    result.update(status='passed_proposal_audit_pending_parent_integration', checks_passed=len(checks),
        kernel_measured_pairs=112, kernel_timing_processes=256, cli_measured_pairs=21, cli_processes=48,
        failure_timeout_missing_processes=0, first_trace_sha256=hashlib.sha256(exact_trace.encode()).hexdigest(),
        scope_changed_files=changed, integration_status='root combined native/reference/sanitizer/ML/five-method gates remain separate; no commit certified')
except Exception as error:
    result.update(status='failed', error=str(error), traceback=traceback.format_exc(), checks_passed=len(checks))
finally:
    result['finished_at_utc'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    result['checks'] = checks
    result['inventory_files'] = len(inventory)
    (OUT / 'final-audit-inventory.json').write_text(json.dumps(inventory, indent=2) + '\n')
    result['inventory_sha256'] = hashlib.sha256((OUT / 'final-audit-inventory.json').read_bytes()).hexdigest()
    (OUT / 'final-audit.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({key:value for key,value in result.items() if key not in ['checks', 'traceback']}), flush=True)
if result['status'] == 'failed':
    raise SystemExit(1)
