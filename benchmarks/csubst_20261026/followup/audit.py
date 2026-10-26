#!/usr/bin/env python3
"""Independently verify the new AA-only epoch from saved files, after timing.

Uses the reviewed initial audit's receipt/transcript parser, never a workload.
The follow-up keeps its own registration,9-pair gates and conditional54-pair
confirmation denominator. Run through the shared execution gateway.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import shlex
import statistics

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
spec = importlib.util.spec_from_file_location('csubst_initial_independent_audit', HERE.parent / 'audit.py')
common = importlib.util.module_from_spec(spec)
spec.loader.exec_module(common)
need, read, sha = common.need, common.read, common.sha
VARIANTS = ('01_aa_propagation', '02_aa_propagation_projection')
BASE = ROOT / 'benchmarks/results/csubst-20261026-followup'
ORIGINAL = ROOT / 'benchmarks/results/csubst-20261026'


def hashlib_sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def gate(rows):
    return (len(rows) == 6 and all(r['pairs'] == 9 and r['exact'] for r in rows)
            and all(r['median_ratio'] <= 1.05 for r in rows)
            and any(r['median_ratio'] <= .95 and r['bootstrap_median_ci95'][1] < 1 for r in rows))


def remove_guard(text, marker):
    """Restore the else branch verbatim, to prove all non20-state code unchanged."""
    need(text.count(marker) == 1, 'Expected exactly one20-state guard')
    begin = text.index(marker)
    line_begin = text.rfind('\n', 0, begin) + 1
    indent = text[line_begin:begin]
    need(not indent.strip(), 'Guard indentation differs')
    def close_brace(opening):
        depth = 0
        for index in range(opening, len(text)):
            if text[index] == '{': depth += 1
            if text[index] == '}': depth -= 1
            if depth == 0: return index
        raise ValueError('Unclosed AA guard')
    first_end = close_brace(text.index('{', begin))
    match = re.match(r'\s*else\s*\{', text[first_end + 1:])
    need(match is not None, 'AA specialization lacks retained generic else path')
    opening = first_end + 1 + match.end() - 1
    ending = close_brace(opening)
    body = text[opening + 1:ending]
    need(body.startswith('\n') and body.endswith(indent), 'Else-body whitespace differs')
    body = body[1:-len(indent)] if indent else body[1:]
    restored = ''.join(line[4:] if line.startswith('    ') else line for line in body.splitlines(True))
    need(text[ending + 1:ending + 2] == '\n', 'Expected guard closing newline')
    return text[:line_begin] + restored + text[ending + 2:]


class FollowupAudit(common.Audit):
    def __init__(self, base, build, original):
        super().__init__(base, build)
        self.original_base = original

    def provenance(self):
        registration = read(self.base / 'registration.json')
        need(registration == read(HERE / 'registration.json'), 'Follow-up registration snapshot differs')
        self.checked_file(self.base / 'registration.json')
        for name, digest in registration['files'].items():
            self.checked_file(HERE / name, digest); self.checks['followup_registered_file_hashes'] += 1
        need(registration['variants'] == list(VARIANTS), 'Follow-up variants differ')
        need(registration['repetitions']['selection'] == registration['repetitions']['confirmation'] == 9,
             'Follow-up must have9 pairs')
        need(registration['planned_selection_pairs'] == 108 and registration['planned_confirmation_pairs_if_passing'] == 54,
             'Follow-up denominators differ')
        need(registration['cells'] == dict(models=['JC', 'GTR+G4+I', 'LG+G4+I'],
              tip_site_sizes=[[16, 512], [64, 1024]], seed=2026102637), 'Follow-up cells differ')
        return dict(status='passed', registration=registration, original_audit_helper_sha256=self.checked_file(HERE.parent / 'audit.py'))

    def sources(self):
        original = common.Audit(self.original_base, self.build)
        result = original.sources()
        self.inventory.update(original.inventory); self.checks.update(original.checks)
        source = original.original
        derived = read(self.base / 'candidates/source-manifest.json')
        need(derived['baseline_sha256'] == sha(self.original_base / 'baseline-source/src/sequence/likelihood.cpp'), 'Baseline source changed')
        details = {}
        for variant in VARIANTS:
            directory = self.base / 'candidates' / variant
            patch = (directory / 'candidate.patch').read_text()
            need(patch == (HERE / (variant + '.patch')).read_text(), 'Registered follow-up patch differs')
            expected = common.apply_patch(source, patch)
            need(expected == (directory / 'likelihood.cpp').read_text(), 'Follow-up patch-derived source differs')
            self.checked_file(directory / 'likelihood.cpp', derived['variants'][variant]['sha256'])
            restored = remove_guard(expected, 'if(substitution.states==20) {')
            if variant == '02_aa_propagation_projection':
                restored = remove_guard(restored, 'if(n==20) {')
            need(restored == source, 'Non20-state source differs from original baseline')
            self.checks['non20_state_source_exact_reconstruction'] += 1
            details[variant] = dict(source_sha256=sha(directory / 'likelihood.cpp'), non20_state_source_exact=True)
        return dict(status='passed', original_baseline=result, variants=details)

    def builds(self):
        for name, digest in read(self.base / 'experiment-build-manifest.json').items():
            self.checked_file(ROOT / name, digest); self.checks['followup_build_inventory'] += 1
        original_manifest = read(self.original_base / 'experiment-build-manifest.json')
        for name in ('baseline', 'replay.o'):
            original = self.original_base / 'tools' / name
            digest = original_manifest[str(original.relative_to(ROOT))]
            self.checked_file(original, digest); self.checked_file(self.base / 'tools' / name, digest)
            self.checks['reused_exact_baseline_binary_or_harness_object'] += 1
        text = (self.build / 'CMakeFiles/aioi_core.dir/flags.make').read_text()
        flags = shlex.split(re.search(r'^CXX_FLAGS = (.*)$', text, re.MULTILINE)[1])
        includes = shlex.split(re.search(r'^CXX_INCLUDES = (.*)$', text, re.MULTILINE)[1])
        compiler = re.search(r'^# compile CXX with (.*)$', text, re.MULTILINE)[1]
        prefix = [compiler, *flags, *includes]; tools = self.base / 'tools'
        need(flags[:3] == ['-O3', '-DNDEBUG', '-std=c++20'], 'Follow-up optimized flags differ')
        for variant in VARIANTS:
            source = self.base / 'candidates' / variant / 'likelihood.cpp'
            self.receipt(tools, variant + '-compile', [*prefix, '-c', source, '-o', tools / (variant + '.o')])
            self.receipt(tools, variant + '-link', [*prefix, tools / 'replay.o', tools / (variant + '.o'),
                '-Wl,-search_paths_first', '-Wl,-headerpad_max_install_names', '-Wl,-rpath,' + str(self.build / 'lib'),
                self.build / 'libaioi_core.a', self.build / 'lib/libhmsbeagle.1.dylib', '-o', tools / variant])
            self.checks['followup_compile_and_link_parity'] += 1
        return dict(status='passed', compiler=compiler, flags=flags, includes=includes)

    def calibration(self):
        cells = []
        for cell in common.CELLS:
            result = self.measured_data(self.base / 'calibration', cell['id'], 'baseline', cell, 8)
            if result is not None:
                edits = max(8, min(8192, math.ceil(8 * 1.0 / statistics.median(result['data']['seconds']))))
                cells.append(dict(cell, edits=edits))
        need(len(cells) == 6 and cells == read(self.base / 'cells.json'), 'Follow-up baseline-only calibration differs')
        return dict(status='passed', cells=cells)

    def verify(self, stage, variants):
        result = super().verify(stage, variants)
        result['compared_values'] = sum(r['values'] or 0 for r in result['checks'])
        result['expected_compared_values'] = 17723664
        if result['status'] == 'complete':
            need(result['planned_processes'] == 48 and result['planned_comparisons'] == 32
                 and result['compared_values'] == 17723664, 'Follow-up verification denominator differs')
        return result

    def measure(self, stage, variants, cells):
        directory = self.base / stage
        plan = [dict(cell=cell, variant=variant, rep=rep,
                     order=['baseline', variant] if rep % 2 == 0 else [variant, 'baseline'])
                for cell in cells for rep in range(9)
                for shift in [rep % len(variants)] for variant in list(variants)[shift:] + list(variants)[:shift]]
        if (directory / 'plan.json').exists(): need(plan == read(directory / 'plan.json'), 'Follow-up timing plan differs')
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
                process_wall_ratio=after['wall_seconds'] / before['wall_seconds'], cpu_ratio=after['cpu_seconds'] / before['cpu_seconds'],
                baseline=before, candidate=after)
            need(record == read(directory / f'pair-{index:03d}.json'), 'Follow-up paired raw result differs')
            records.append(record); self.checks['followup_recomputed_pair_records'] += 1
        summaries = []
        for cell in cells:
            for variant in variants:
                rows = [r for r in records if r['cell'] == cell['id'] and r['variant'] == variant]
                if not rows: continue
                ratios = [r['kernel_ratio'] for r in rows]
                summaries.append(dict(cell=cell['id'], variant=variant, pairs=len(rows), exact=all(r['exact'] for r in rows),
                    median_ratio=statistics.median(ratios), bootstrap_median_ci95=common.bootstrap(ratios),
                    process_wall_ratio=statistics.median(r['process_wall_ratio'] for r in rows),
                    cpu_ratio=statistics.median(r['cpu_ratio'] for r in rows),
                    baseline_seconds=statistics.median(r['baseline']['data']['seconds'][0] for r in rows),
                    candidate_seconds=statistics.median(r['candidate']['data']['seconds'][0] for r in rows),
                    baseline_peak_rss_bytes=statistics.median(r['baseline']['peak_rss_bytes'] for r in rows),
                    candidate_peak_rss_bytes=statistics.median(r['candidate']['peak_rss_bytes'] for r in rows)))
        if (directory / 'summary.json').exists(): need(summaries == read(directory / 'summary.json'), 'Follow-up medians/CI differ')
        passing = [v for v in variants if gate([r for r in summaries if r['variant'] == v])] if not missing else []
        return dict(status='passed' if not missing and all(r['exact'] for r in records) else 'incomplete-or-different',
            planned_pairs=len(plan), planned_processes=len(plan) * 2, observed_pairs=len(records), missing_pairs=missing,
            passing=passing, summaries=summaries)

    def selection(self):
        verification = self.details['verification']; eligible = [v for v in VARIANTS if v in verification['eligible']]
        need(read(self.base / 'numerical-gate.json') == dict(eligible=eligible, checks=verification['checks']), 'Follow-up numerical gate differs')
        if not eligible: return dict(status='no-numerically-eligible-candidate', passing=[])
        return self.measure('selection', eligible, self.details['calibration']['cells'])

    def confirmation(self):
        passing = self.details['selection']['passing']
        if self.details['selection']['status'] == 'no-numerically-eligible-candidate':
            return dict(status='not-required-numerical-rejection', performance_gate_passed=False, conditional_pair_denominator=54)
        decision = read(self.base / 'selection-decision.json')
        need(decision['selection_passing'] == passing, 'Follow-up performance gate differs')
        if not passing:
            need(decision['confirmation_status'] == 'not-required-no-passing-candidate', 'Unexpected follow-up confirmation')
            return dict(status='not-required-no-passing-candidate', performance_gate_passed=False, conditional_pair_denominator=54)
        def rank(variant):
            ratios = [r['median_ratio'] for r in self.details['selection']['summaries'] if r['variant'] == variant and r['cell'].startswith('LG')]
            need(len(ratios) == 2, 'AA ranking denominator differs')
            return math.exp(sum(math.log(x) for x in ratios) / 2), variant
        selected = min(passing, key=rank)
        need(decision['selected_variant'] == selected, 'Follow-up predeclared AA ranking differs')
        self.checked_file(self.base / 'candidates' / selected / 'likelihood.cpp', decision['selected_source_sha256'])
        self.checked_file(self.base / 'tools' / selected, decision['selected_binary_sha256'])
        result = self.measure('confirmation', [selected], self.details['calibration']['cells'])
        passed = selected in result['passing']
        need(decision['confirmation_status'] == ('pass' if passed else 'reject'), 'Follow-up confirmation gate differs')
        return dict(result, selected_variant=selected, performance_gate_passed=passed, conditional_pair_denominator=54)

    def integration(self):
        path = self.original_base / 'integration.json'
        if not path.exists(): return dict(status='not-yet-integrated')
        document = read(path); self.checked_file(path)
        before_source, final_source = self.original_base / 'integration-before-source', self.original_base / 'final-source'
        support_path = self.original_base / 'validation-support.json'
        support_files = {}
        if support_path.exists():
            support = read(support_path); self.checked_file(support_path)
            bundle_manifest = ROOT / 'aioi_codex_spec_v0.3.0/manifest_sha256.json'
            expected = {'aioi_codex_spec_v0.3.0/' + name: digest
                        for name, digest in read(bundle_manifest)['files'].items()}
            expected['aioi_codex_spec_v0.3.0/manifest_sha256.json'] = sha(bundle_manifest)
            need(support['extra_validation_files'] == expected,
                 'Validation-support copy must match the unchanged original bundle exactly')
            support_files = expected
        generated_caches = {}
        for folder, field in ((before_source, 'before_files'), (final_source, 'final_files')):
            manifest = document[field]
            need(len(manifest) == 541, 'Integration frozen-file denominator differs')
            for name, digest in manifest.items():
                self.checked_file(folder / name, digest)
                self.checks['integration_frozen_file_hashes'] += 1
            for name, digest in support_files.items():
                need(name not in manifest, 'Validation support overwrites a frozen file')
                self.checked_file(folder / name, digest)
                self.checks['identical_validation_support_files'] += 1
            observed = {str(p.relative_to(folder)) for p in folder.rglob('*') if p.is_file()}
            extras = sorted(observed - manifest.keys() - support_files.keys())
            unexpected = [name for name in extras if not (name.endswith('.pyc') and '__pycache__' in Path(name).parts)]
            generated_caches[field] = {name: self.checked_file(folder / name) for name in extras}
            need(not unexpected, 'Unrecorded non-bytecode source files require investigation: ' + repr(unexpected))
        before, after = document['before_files'], document['final_files']
        need(before.keys() == after.keys() and [k for k in before if before[k] != after[k]] == ['src/sequence/likelihood.cpp'],
             'Common-before/final source differ outside selected likelihood implementation')
        original = (self.original_base / 'baseline-source/src/sequence/likelihood.cpp').read_text()
        prior = (before_source / 'src/sequence/likelihood.cpp').read_text()
        final = (final_source / 'src/sequence/likelihood.cpp').read_text()
        decision = read(self.base / 'selection-decision.json')
        selected = (self.base / 'candidates' / decision['selected_variant'] / 'likelihood.cpp').read_text()
        need(document['original_source_sha256'] == hashlib_sha(original)
             and document['before_source_sha256'] == hashlib_sha(prior)
             and document['integrated_likelihood_sha256'] == hashlib_sha(final)
             and document['isolated_selected_source_sha256'] == hashlib_sha(selected), 'Integrated source hashes differ')
        need(common.apply_patch(original, document['foreign_patch']) == prior
             and common.apply_patch(prior, document['own_patch']) == final
             and common.apply_patch(selected, document['foreign_patch']) == final,
             'Foreign/common/selected source composition differs')
        self.checks['exact_foreign_and_selected_patch_composition'] += 3
        result = dict(status='passed', frozen_files_per_source=541, only_changed_file='src/sequence/likelihood.cpp',
            comparison_baseline=document['comparison_baseline'], actual_candidate=document['actual_candidate'],
            generated_import_cache_extras=generated_caches,
            added_identical_validation_files_per_source=len(support_files),
            interpretation='Foreign transition change present in both complete-CLI engines; fixed-work isolated kernel precedes that independent change.')
        builds = [ROOT / document[k] for k in ('comparison_baseline', 'actual_candidate')]
        flags = [p.parent / 'CMakeFiles/aioi_core.dir/flags.make' for p in builds]
        if all(p.exists() for p in flags):
            normalized = []
            for path, source in zip(flags, (before_source, final_source)):
                text = path.read_text().replace(str(source), '/SOURCE')
                normalized.append([line for line in text.splitlines() if line.startswith(('CXX_FLAGS =', 'CXX_INCLUDES =', 'CXX_DEFINES =', '# compile CXX with'))])
                self.checked_file(path)
            need(normalized[0] == normalized[1], 'Actual paired core compiler flags differ')
            result['actual_core_compiler_flags_equal'] = True
        else: result['actual_core_compiler_flags_equal'] = 'not-yet-built'
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=BASE)
    parser.add_argument('--original', type=Path, default=ORIGINAL)
    parser.add_argument('--baseline-build', type=Path, default=ROOT / 'build-csubst-baseline-20261026')
    parser.add_argument('--output', type=Path, required=True); args = parser.parse_args()
    if os.environ.get('AIOI_ROUND2_LOCK_HELD') != '1': parser.error('Use shared run_serial.py after timing')
    audit = FollowupAudit(args.base.resolve(), args.baseline_build.resolve(), args.original.resolve())
    audit.section('provenance', audit.provenance); audit.section('sources', audit.sources); audit.section('builds', audit.builds)
    audit.section('verification', lambda: audit.verify('verification', list(VARIANTS)))
    audit.section('calibration', audit.calibration); audit.section('selection', audit.selection)
    audit.section('confirmation', audit.confirmation); audit.section('contracts', audit.contracts)
    audit.section('integration', audit.integration)
    result = audit.result()
    result['followup_audit_sha256'] = sha(__file__)
    result['planned_selection_pairs'] = 108; result['conditional_confirmation_pairs'] = 54
    with args.output.open('x') as output: output.write(json.dumps(result, indent=2, allow_nan=False) + '\n')
    print(json.dumps({k: result[k] for k in ('status', 'issues', 'checks', 'receipt_statuses', 'planned_receipt_slots')}))
    if result['status'] != 'passed': raise SystemExit(1)


if __name__ == '__main__':
    main()
