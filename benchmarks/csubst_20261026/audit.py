#!/usr/bin/env python3
"""Audit saved CSUBST-study evidence after timing; never launch a workload.

Run through the shared run_serial.py and choose a new --output path. Missing,
failed and unreceipted slots stay explicit; incomplete evidence cannot pass.
"""
import argparse
from collections import Counter
import difflib
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import shlex
import statistics

ROOT = Path(__file__).resolve().parents[2]
EXP = Path(__file__).resolve().parent
BASE = ROOT / 'benchmarks/results/csubst-20261026'
VARIANTS = ('01_propagation', '02_row_schedule', '03_projection')
MODELS = ('JC', 'JC+I', 'GTR+G4+I', 'HKY+G8+I', 'LG', 'LG+G4+I', 'WAG+G8+I', 'LG+G16+I')
CELLS = [dict(id=f'{model}-{tips}-{sites}', datatype=datatype, model=model, tips=tips, sites=sites)
         for datatype, model in (('dna', 'JC'), ('dna', 'GTR+G4+I'), ('aa', 'LG+G4+I'))
         for tips, sites in ((16, 512), (64, 1024))]
FNV_START, FNV_PRIME, UINT64 = 1469598103934665603, 1099511628211, (1 << 64) - 1


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def need(condition, message):
    if not condition:
        raise ValueError(message)


def bootstrap(values):
    rng = random.Random(20261026)
    samples = sorted(statistics.median(rng.choices(values, k=len(values))) for _ in range(5000))
    return [samples[125], samples[4874]]


def gate(rows):
    return (len(rows) == len(CELLS) and all(r['pairs'] == 7 and r['exact'] for r in rows)
            and all(r['median_ratio'] <= 1.05 for r in rows)
            and any(r['median_ratio'] <= .95 and r['bootstrap_median_ci95'][1] < 1 for r in rows))


def apply_patch(original, patch):
    """Independently apply unified hunks, checking original context bytes."""
    lines, changes = original.splitlines(True), patch.splitlines(True)
    result, cursor, index = [], 0, 2
    while index < len(changes):
        match = re.fullmatch(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@[^\n]*\n?', changes[index])
        need(match is not None, 'Malformed candidate patch hunk')
        start = int(match[1]) - 1
        need(start >= cursor, 'Overlapping patch hunks')
        result.extend(lines[cursor:start]); cursor = start; index += 1
        while index < len(changes) and not changes[index].startswith('@@ '):
            line = changes[index]
            need(line[:1] in (' ', '-', '+'), 'Unsupported patch line')
            if line[:1] in (' ', '-'):
                need(cursor < len(lines) and lines[cursor] == line[1:], 'Patch original context differs')
                cursor += 1
            if line[:1] in (' ', '+'):
                result.append(line[1:])
            index += 1
    result.extend(lines[cursor:])
    return ''.join(result)


class Audit:
    def __init__(self, base, build):
        self.base, self.build = base, build
        self.checks, self.issues, self.statuses = Counter(), [], Counter()
        self.inventory, self.receipts, self.details = {}, [], {}

    def checked_file(self, path, expected=None):
        digest = sha(path)
        if expected is not None:
            need(digest == expected, f'SHA256 differs: {path}')
        self.inventory[str(path)] = digest
        return digest

    def section(self, name, callback):
        try:
            self.details[name] = callback()
        except (ValueError, KeyError, TypeError, IndexError, OSError, ZeroDivisionError) as error:
            self.issues.append(dict(section=name, error=str(error)))
            self.details[name] = dict(status='failed', error=str(error))

    def provenance(self):
        original_path = self.base / 'registration.json'; original = read(original_path)
        need(original == read(EXP / 'registration.json'), 'Archived original preregistration differs')
        effective = dict(original['files'])
        history = [dict(path=str(original_path), sha256=self.checked_file(original_path),
                        registered_utc=original['registered_utc'], files=original['files'])]
        amendments = sorted(self.base.glob('registration-amendment-*.json'))
        need(len(amendments) >= 2, 'Both premeasurement amendments are required')
        previous_time = original['registered_utc']
        for path in amendments:
            amendment = read(path)
            need(amendment['before_measurement'] is True, 'Amendment is not premeasurement')
            need(amendment['registered_utc'] > previous_time, 'Amendment chronology differs')
            previous_time = amendment['registered_utc']
            history.append(dict(path=str(path), sha256=self.checked_file(path), **amendment))
            effective.update(amendment['files'])
        for name, digest in effective.items():
            self.checked_file(EXP / name, digest)
            self.checks['effective_registered_file_hashes'] += 1
        need(original['candidates'] == list(VARIANTS), 'Registered variants differ')
        need(original['repetitions']['selection'] == original['repetitions']['confirmation'] == 7,
             'Registered repetition count differs')
        self.checks['original_registration_and_amendments'] += len(history)
        return dict(status='passed', history=history, effective_files=effective,
            superseded_version_limit='Superseded hashes are declarations; old code-byte snapshots were not retained. Effective measured bytes are independently rehashed.')

    def sources(self):
        path = self.base / 'baseline-manifest.json'; manifest = read(path)
        self.checked_file(path); source = self.base / 'baseline-source'
        need(len(manifest['source_files']) == 536, 'Frozen baseline denominator differs from536')
        # The frozen536-file inventory intentionally includes four pre-existing
        # Python bytecode files. Verify every recorded file, including those.
        observed = {str(p.relative_to(source)) for p in source.rglob('*') if p.is_file()}
        need(observed == set(manifest['source_files']), 'Frozen source inventory differs')
        for name, digest in manifest['source_files'].items():
            self.checked_file(source / name, digest); self.checks['baseline_source_files'] += 1
        original = (source / 'src/sequence/likelihood.cpp').read_text()
        derived = read(self.base / 'contraction-variants/source-manifest.json')
        need(derived['baseline_sha256'] == sha(source / 'src/sequence/likelihood.cpp'), 'Derived baseline SHA differs')
        sources = {}
        for variant in (*VARIANTS, '99_combined'):
            directory = self.base / 'contraction-variants' / variant
            patch = (directory / 'candidate.patch').read_text()
            need(patch == (EXP / (variant + '.patch')).read_text(), 'Registered patch differs')
            content = apply_patch(original, patch)
            need(content == (directory / 'likelihood.cpp').read_text(), 'Patch-derived candidate bytes differ')
            self.checked_file(directory / 'likelihood.cpp', derived['variants'][variant]['sha256'])
            self.checked_file(directory / 'candidate.patch'); sources[variant] = content
            self.checks['independently_derived_candidate_sources'] += 1
        self.original, self.variant_sources = original, sources
        return dict(status='passed', baseline_files=536, baseline_manifest_sha256=sha(path),
                    derived_source_sha256={v: hashlib.sha256(s.encode()).hexdigest() for v, s in sources.items()})

    def receipt(self, directory, label, argv):
        path = directory / (label + '.receipt.json')
        stdout, stderr = directory / (label + '.stdout'), directory / (label + '.stderr')
        slot = dict(directory=str(directory), label=label)
        if not path.is_file():
            slot['status'] = 'unreceipted' if stdout.exists() or stderr.exists() else 'not-run'
            self.statuses[slot['status']] += 1; self.receipts.append(slot)
            return None
        record = read(path); self.checked_file(path)
        need(record['label'] == label and record['argv'] == list(map(str, argv)), 'Receipt command differs: ' + label)
        self.checked_file(stdout, record['stdout_sha256']); self.checked_file(stderr)
        need(all(math.isfinite(record[k]) and record[k] >= 0 for k in ('wall_seconds', 'cpu_seconds', 'peak_rss_bytes')),
             'Invalid resource receipt: ' + label)
        slot.update(status='success' if record['exit_code'] == 0 else 'failed', exit_code=record['exit_code'])
        self.statuses[slot['status']] += 1; self.receipts.append(slot)
        self.checks['receipt_command_exit_resources_stdout_sha256'] += 1
        return (record, stdout.read_bytes()) if record['exit_code'] == 0 else None

    def argv(self, variant, mode, cell, edits, shape='balanced'):
        return [self.base / 'tools' / variant, mode, cell['datatype'], cell['model'],
                cell['tips'], cell['sites'], 1, edits, shape]

    def builds(self):
        for name, digest in read(self.base / 'experiment-build-manifest.json').items():
            self.checked_file(ROOT / name, digest); self.checks['frozen_build_inventory'] += 1
        text = (self.build / 'CMakeFiles/aioi_core.dir/flags.make').read_text()
        flags = shlex.split(re.search(r'^CXX_FLAGS = (.*)$', text, re.MULTILINE)[1])
        includes = shlex.split(re.search(r'^CXX_INCLUDES = (.*)$', text, re.MULTILINE)[1])
        compiler = re.search(r'^# compile CXX with (.*)$', text, re.MULTILINE)[1]
        prefix = [compiler, *flags, *includes]
        need(flags[:3] == ['-O3', '-DNDEBUG', '-std=c++20'], 'Baseline optimized C++20 flags differ')
        tools = self.base / 'tools'
        self.receipt(tools, 'harness', [*prefix, '-c', EXP / 'contraction_replay.cpp', '-o', tools / 'replay.o'])
        variants = ['baseline', *VARIANTS, '99_combined']
        if (tools / '98_selected').exists(): variants.append('98_selected')
        for variant in variants:
            source = (self.base / 'baseline-source/src/sequence/likelihood.cpp' if variant == 'baseline'
                      else self.base / 'contraction-variants' / variant / 'likelihood.cpp')
            self.receipt(tools, variant + '-compile', [*prefix, '-c', source, '-o', tools / (variant + '.o')])
            self.receipt(tools, variant + '-link', [*prefix, tools / 'replay.o', tools / (variant + '.o'),
                '-Wl,-search_paths_first', '-Wl,-headerpad_max_install_names', '-Wl,-rpath,' + str(self.build / 'lib'),
                self.build / 'libaioi_core.a', self.build / 'lib/libhmsbeagle.1.dylib', '-o', tools / variant])
            self.checked_file(source); self.checked_file(tools / variant); self.checked_file(tools / (variant + '.o'))
            self.checks['compile_flags_and_link_parity'] += 1
        return dict(status='passed', compiler=compiler, flags=flags, includes=includes, variants=variants)

    def verify(self, stage, variants):
        checks = []
        for model in MODELS:
            cell = dict(datatype='aa' if model.startswith(('LG', 'WAG')) else 'dna', model=model, tips=8, sites=24)
            for shape in ('balanced', 'ladder'):
                results = {}
                for variant in ('baseline', *variants):
                    label = model + '-' + shape + '-' + variant
                    result = self.receipt(self.base / stage, label, self.argv(variant, 'verify', cell, 8, shape))
                    if result is None: continue
                    _, raw = result; lines = raw.splitlines()
                    need(len(lines) == 2, 'Full IEEE transcript missing: ' + label)
                    bits = [int(v) for v in lines[0].split()]; meta = json.loads(lines[1]); digest = FNV_START
                    for value in bits:
                        need(0 <= value <= UINT64, 'IEEE word out of range')
                        digest = ((digest ^ value) * FNV_PRIME) & UINT64
                    need(meta == dict(mode='verify', shape=shape, count=len(bits), digest=digest),
                         'Full IEEE transcript count/digest differs: ' + label)
                    results[variant] = raw, meta; self.checks['complete_IEEE_transcript_count_digest'] += 1
                for variant in variants:
                    complete = 'baseline' in results and variant in results
                    exact = complete and results['baseline'][0] == results[variant][0]
                    check = dict(model=model, shape=shape, variant=variant, exact=exact,
                                 values=results['baseline'][1]['count'] if 'baseline' in results else None)
                    checks.append(check)
                    if complete:
                        need(check == read(self.base / stage / (model + '-' + shape + '-' + variant + '-comparison.json')),
                             'Saved numerical comparison differs')
        saved = self.base / (stage + '.json')
        if saved.exists(): need(checks == read(saved), 'Numerical verification ledger differs')
        eligible = [v for v in variants if all(c['exact'] for c in checks if c['variant'] == v)]
        return dict(status='complete' if all(c['values'] is not None for c in checks) else 'incomplete',
                    planned_processes=16 * (1 + len(variants)), planned_comparisons=16 * len(variants),
                    eligible=eligible, checks=checks)

    def measured_data(self, directory, label, variant, cell, edits):
        result = self.receipt(directory, label, self.argv(variant, 'measure', cell, edits))
        if result is None: return None
        receipt, raw = result; data = json.loads(raw)
        need(data['mode'] == 'measure' and data['tips'] == cell['tips'] and data['sites'] == cell['sites']
             and data['edits'] == edits and data['count'] == 8 * edits and 1 <= data['patterns'] <= cell['sites']
             and len(data['seconds']) == len(data['digests']) == 1
             and all(math.isfinite(t) and t > 0 for t in data['seconds'])
             and data['digest'] == (FNV_START ^ data['digests'][0]), 'Fixed-work fields differ: ' + label)
        self.checks['fixed_work_count_digest_fields'] += 1
        return dict(receipt, data=data)

    def calibration(self):
        expected = []
        for cell in CELLS:
            result = self.measured_data(self.base / 'calibration', cell['id'], 'baseline', cell, 8)
            if result is not None:
                edits = max(8, min(512, math.ceil(8 * .25 / statistics.median(result['data']['seconds']))))
                expected.append(dict(cell, edits=edits))
        need(len(expected) == len(CELLS), 'Baseline calibration incomplete')
        need(expected == read(self.base / 'cells.json'), 'Baseline-only calibrated work differs')
        return dict(status='passed', cells=expected)

    def measure(self, stage, variants, cells):
        directory = self.base / stage
        plan = [dict(cell=cell, variant=variant, rep=rep,
                     order=['baseline', variant] if rep % 2 == 0 else [variant, 'baseline'])
                for cell in cells for rep in range(7)
                for shift in [rep % len(variants)] for variant in list(variants)[shift:] + list(variants)[:shift]]
        if (directory / 'plan.json').exists(): need(plan == read(directory / 'plan.json'), 'Timing slots differ: ' + stage)
        records, missing = [], []
        for index, pair in enumerate(plan):
            outputs = {}
            for variant in pair['order']:
                label = f"{pair['cell']['id']}-{pair['variant']}-{pair['rep']}-{variant}"
                result = self.measured_data(directory, label, variant, pair['cell'], pair['cell']['edits'])
                if result is not None: outputs[variant] = result
            if len(outputs) != 2: missing.append(index); continue
            before, after = outputs['baseline'], outputs[pair['variant']]
            exact = all(before['data'][key] == after['data'][key] for key in ('count', 'digest', 'digests', 'patterns', 'edits'))
            record = dict(cell=pair['cell']['id'], variant=pair['variant'], rep=pair['rep'], exact=exact,
                kernel_ratio=statistics.median(after['data']['seconds']) / statistics.median(before['data']['seconds']),
                process_wall_ratio=after['wall_seconds'] / before['wall_seconds'],
                cpu_ratio=after['cpu_seconds'] / before['cpu_seconds'], baseline=before, candidate=after)
            saved = directory / f'pair-{index:03d}.json'
            need(saved.exists() and record == read(saved), 'Saved pair differs: ' + str(saved))
            records.append(record); self.checks['independently_recomputed_pair_records'] += 1
        summaries = []
        for cell in cells:
            for variant in variants:
                rows = [r for r in records if r['cell'] == cell['id'] and r['variant'] == variant]
                if not rows: continue
                ratios = [r['kernel_ratio'] for r in rows]
                summaries.append(dict(cell=cell['id'], variant=variant, pairs=len(rows), exact=all(r['exact'] for r in rows),
                    median_ratio=statistics.median(ratios), bootstrap_median_ci95=bootstrap(ratios),
                    process_wall_ratio=statistics.median(r['process_wall_ratio'] for r in rows),
                    cpu_ratio=statistics.median(r['cpu_ratio'] for r in rows),
                    baseline_seconds=statistics.median(r['baseline']['data']['seconds'][0] for r in rows),
                    candidate_seconds=statistics.median(r['candidate']['data']['seconds'][0] for r in rows),
                    baseline_peak_rss_bytes=statistics.median(r['baseline']['peak_rss_bytes'] for r in rows),
                    candidate_peak_rss_bytes=statistics.median(r['candidate']['peak_rss_bytes'] for r in rows)))
        saved_summary = directory / 'summary.json'
        if saved_summary.exists(): need(summaries == read(saved_summary), 'Recomputed medians/CI differ: ' + stage)
        passing = [v for v in variants if gate([r for r in summaries if r['variant'] == v])] if not missing else []
        return dict(status='passed' if not missing and all(r['exact'] for r in records) else 'incomplete-or-different',
                    planned_pairs=len(plan), planned_processes=len(plan) * 2, observed_pairs=len(records),
                    missing_pairs=missing, passing=passing, summaries=summaries)

    def selection(self):
        verification = self.details['verification']; eligible = [v for v in VARIANTS if v in verification['eligible']]
        need(read(self.base / 'numerical-gate.json') == dict(eligible=eligible, checks=verification['checks']), 'Numerical gate differs')
        if not eligible: return dict(status='no-numerically-eligible-candidate', passing=[])
        return self.measure('selection', eligible, self.details['calibration']['cells'])

    def confirmation(self):
        passing = self.details['selection']['passing']
        if self.details['selection']['status'] == 'no-numerically-eligible-candidate':
            return dict(status='not-required-numerical-rejection', adopted=False)
        decision = read(self.base / 'selection-decision.json')
        need(decision['selection_passing'] == passing, 'Gate-based selection differs')
        if not passing:
            need(decision['confirmation_status'] == 'not-required-no-passing-candidate', 'Unexpected confirmation state')
            return dict(status='not-required-no-passing-candidate', adopted=False)
        selected = passing[0] if len(passing) == 1 else '98_selected'
        need(decision['selected_variant'] == selected, 'Unexpected selected variant')
        original = self.original.splitlines(True); edits = []
        for variant in passing:
            changed = self.variant_sources[variant].splitlines(True)
            for tag, a, b, c, d in difflib.SequenceMatcher(None, original, changed, autojunk=False).get_opcodes():
                if tag != 'equal': edits.append((a, b, changed[c:d]))
        edits.sort(key=lambda e: e[0])
        need(all(edits[i - 1][1] <= edits[i][0] for i in range(1, len(edits))), 'Selected changes overlap')
        expected = list(original)
        for a, b, replacement in reversed(edits): expected[a:b] = replacement
        expected = ''.join(expected); path = self.base / 'contraction-variants' / selected / 'likelihood.cpp'
        need(expected == path.read_text(), 'Selected source is not exact union of passing changes')
        self.checked_file(path, decision['selected_source_sha256'])
        if selected == '98_selected':
            verification = self.verify('selected-verification', [selected])
            need(verification['eligible'] == [selected], 'Union numerical verification failed')
            self.details['selected_verification'] = verification
        result = self.measure('confirmation', [selected], self.details['calibration']['cells'])
        passed = selected in result['passing']
        need(decision['confirmation_status'] == ('pass' if passed else 'reject'), 'Confirmation gate differs')
        return dict(result, selected_variant=selected, adopted=passed, selected_source_sha256=sha(path))

    def contracts(self):
        protocol = read(EXP / 'cli_protocol.json')
        need(protocol['exclusions'] == ['git_commit', 'software_version', 'local_msc_profile_seconds',
                                       'runtime.seconds', 'runtime.peak_rss_bytes'], 'Unexpected CLI comparison exclusion')
        self.checked_file(EXP / 'cli_pairs.py', protocol['driver_sha256'])
        bundle = ROOT / 'aioi_codex_spec_v0.3.0'; manifest = read(bundle / 'manifest_sha256.json')
        for name, digest in manifest['files'].items():
            self.checked_file(bundle / name, digest); self.checks['original_specification_bundle_files'] += 1
        return dict(status='passed', cli_comparison_review='Retains full model/substitution_Q, input SHA, backend, search/optimizer/work, embedded output trees, exact trace; only listed metadata/timings and argv executable/prefix normalized.',
                    cli_exclusions=protocol['exclusions'], original_bundle_files=len(manifest['files']))

    def result(self):
        incomplete = {s: n for s, n in self.statuses.items() if s != 'success' and n}
        return dict(status='passed' if not self.issues and not incomplete else 'failed', issues=self.issues,
                    checks=dict(self.checks), receipt_statuses=dict(self.statuses), planned_receipt_slots=len(self.receipts),
                    incomplete_slots=[r for r in self.receipts if r['status'] != 'success'], sections=self.details,
                    artifact_inventory=self.inventory, audit_sha256=sha(__file__),
                    limits='No workload rerun. CI measures repeat-level timing uncertainty on shared macOS, not biological population uncertainty. Superseded code-byte snapshots were not retained.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=BASE)
    parser.add_argument('--baseline-build', type=Path, default=ROOT / 'build-csubst-baseline-20261026')
    parser.add_argument('--output', type=Path, required=True); args = parser.parse_args()
    if os.environ.get('AIOI_ROUND2_LOCK_HELD') != '1':
        parser.error('Run through benchmarks/performance_round2_20261023/run_serial.py after timing ends')
    audit = Audit(args.base.resolve(), args.baseline_build.resolve())
    audit.section('provenance', audit.provenance); audit.section('sources', audit.sources)
    audit.section('builds', audit.builds)
    audit.section('verification', lambda: audit.verify('verification', [*VARIANTS, '99_combined']))
    audit.section('calibration', audit.calibration); audit.section('selection', audit.selection)
    audit.section('confirmation', audit.confirmation); audit.section('contracts', audit.contracts)
    result = audit.result()
    with args.output.open('x') as output: output.write(json.dumps(result, indent=2, allow_nan=False) + '\n')
    print(json.dumps({k: result[k] for k in ('status', 'issues', 'checks', 'receipt_statuses', 'planned_receipt_slots')}))
    if result['status'] != 'passed': raise SystemExit(1)


if __name__ == '__main__':
    main()
