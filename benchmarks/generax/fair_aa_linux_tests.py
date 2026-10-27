"""Registered AA/model and Linux collection contracts; development only."""
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import fair_compare as f
import fair_compare_linux as linux
from generax_newick import safe_unquote


class RegisteredAA(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        source = self.root / 'source'
        source.mkdir()
        texts = {'species.nwk': '(A,B);', 'initial.nwk': '(a,b);',
                 'truth.nwk': '(a,b);', 'mapping.tsv': 'gene\tspecies\na\tA\nb\tB\n',
                 'alignment.fasta': '>a\nARND\n>b\nARNE\n'}
        for name, text in texts.items():
            (source / name).write_text(text)
        self.record = dict(id='aa', family='family', suite='AA', sites=4, genes=2,
                           directory=str(source), alignment=str(source / 'alignment.fasta'),
                           initial=str(source / 'initial.nwk'), truth=str(source / 'truth.nwk'),
                           datatype='aa', model='WAG')
        f.dump(source / 'datasets.json', [self.record])
        f.dump(source / 'input-sha256.json', {name: f.sha(source / name) for name in texts})
        self.recipe = dict(sources=[dict(directory='source', select='all', namespace='test')],
                           substitution_models=['LG+G4+I', 'WAG'], budget_seconds=60,
                           aioi_total_cap=10**12, aioi_max_rounds=10**8,
                           repetitions=1, seed=0, spr_radius=5, timing_epoch='test-aa')

    def dataset(self):
        with patch.object(f, 'ROOT', self.root):
            return f.datasets(self.recipe)[0]

    def test_explicit_model_scope_and_datatype_do_not_fall_back(self):
        self.assertEqual(self.dataset()['model'], 'WAG')
        self.recipe.pop('substitution_models')
        with self.assertRaisesRegex(ValueError, 'outside registered suite'):
            self.dataset()
        self.recipe['substitution_models'] = ['WAG']
        self.record['datatype'] = 'dna'
        f.dump(self.root / 'source/datasets.json', [self.record])
        with self.assertRaisesRegex(ValueError, 'datatype'):
            self.dataset()

    def test_all_five_commands_keep_model_and_full_native_round_allowance(self):
        dataset = self.dataset()
        for method in f.METHODS:
            args = f.command(dataset, method, Path('/binary'), self.recipe, self.root)
            if method.startswith('aioi'):
                self.assertEqual(args[args.index('--datatype') + 1], 'aa')
                self.assertEqual(args[args.index('--model') + 1], 'WAG')
                self.assertEqual(args[args.index('--max-rounds') + 1], '100000000')
                self.assertNotIn('--time-limit', args)
            else:
                self.assertIn('subst_model = WAG\n', f.families_text(dataset, '/map'))

    def test_model_rounds_progress_and_parallel_conditions_identify_execution(self):
        dataset = self.dataset()
        engine = dict(executable_sha256='binary', libraries={'lib': 'library'})
        host = dict(platform='test', processor='cpu', threads=1, environment={}, collector='test')
        def key(method='aioi_DTL'):
            return f.identity(dataset, method, engine, self.recipe, host, 0)
        original, external = key(), key('GeneRax_DTL')
        self.recipe['aioi_max_rounds'] = 100
        self.assertNotEqual(key(), original)
        self.assertEqual(key('GeneRax_DTL'), external)
        self.recipe['aioi_max_rounds'] = 10**8
        self.recipe['progress_interval_seconds'] = 30
        self.assertNotEqual(key(), original)
        self.assertIn('/OUTPUT/progress.jsonl', key()['argv'])
        self.recipe.pop('progress_interval_seconds')
        self.recipe['shared_parallel_scope'] = {'workers': 4, 'scheduler_limit_seconds': 21600}
        self.assertNotEqual(key(), original)
        self.assertNotEqual(key('GeneRax_DTL'), external)
        self.recipe.pop('shared_parallel_scope')
        dataset['model'] = 'LG+G4+I'
        self.assertNotEqual(key(), original)
        self.assertNotEqual(key('GeneRax_DTL'), external)

    def test_saved_native_model_must_match_registered_model(self):
        (self.root / 'aioi.gene_tree.nwk').write_text('(a,b);')
        model = dict(datatype='aa', reconciliation='DTL', substitution='WAG',
                     parameter_mode='ml', criterion='ml', x_penalty=0, eta=0)
        run = dict(model=model, runtime={'threads': 1}, msc_eta=None, local_msc=None,
                   search=dict(final_verification_evaluations=1, evaluations=10, stop_reason='converged'),
                   scores={'objective_value': -10}, parameter_diagnostics=None)
        f.dump(self.root / 'aioi.run.json', run)
        self.assertEqual(f.outputs(self.root, 'aioi_DTL', self.recipe, 'WAG')['objective'], -10)
        with self.assertRaisesRegex(ValueError, 'method contract'):
            f.outputs(self.root, 'aioi_DTL', self.recipe, 'LG+G4+I')

    def test_saved_external_model_cannot_be_silently_reinterpreted(self):
        folder = self.root / 'generax/results/family'
        folder.mkdir(parents=True)
        (folder / 'geneTree.newick').write_text('(a,b);')
        (self.root / 'input-config').mkdir()
        (self.root / 'input-config/families.txt').write_text('subst_model = JC\n')
        with self.assertRaisesRegex(ValueError, 'substitution model'):
            f.outputs(self.root, 'GeneRax_DTL', self.recipe, 'WAG')

    def test_latest_saved_external_gamma_and_invariant_components(self):
        previous = self.root / 'generax/gene_optimization_9/checkpoints/family'
        previous.parent.mkdir(parents=True)
        previous.write_text('(a,b);\nWAG\n')
        latest = self.root / 'generax/gene_optimization_10/checkpoints/family'
        latest.parent.mkdir(parents=True)
        latest.write_text('(a,b);\nLG+G4m{1}\n')
        with self.assertRaisesRegex(ValueError, 'saved AA model'):
            f.external_aa_model(self.root, 'LG+G4+I')
        latest.write_text('(a,b);\nLG+IU{0.3}+G4m{0.45}\n')
        self.assertEqual(f.external_aa_model(self.root, 'LG+G4+I'), 'LG+IU{0.3}+G4m{0.45}')
        with self.assertRaisesRegex(ValueError, 'saved AA model'):
            f.external_aa_model(self.root, 'WAG')
        latest.write_text('(a,b);\nWAG+G8m{1}\n')
        with self.assertRaisesRegex(ValueError, 'saved AA model'):
            f.external_aa_model(self.root, 'WAG')


    def test_newick_adapter_preserves_every_parsed_field(self):
        text = "(('a':0.050000000000000003,'b':0)'inner':.7,'c':.2);\n"
        converted = safe_unquote(text)
        self.assertEqual(f.parse(text), f.parse(converted))
        self.assertNotIn("'", converted)
        for unsafe in ["('a b':.1,c:.2);", "('a''b':.1,c:.2);"]:
            with self.assertRaisesRegex(ValueError, 'requiring quotes'):
                safe_unquote(unsafe)

    def test_newick_adapter_changes_only_external_input_keys(self):
        dataset = self.dataset()
        for role in ('species', 'initial'):
            path = Path(dataset['paths'][role])
            path.write_text("('A':.1,'B':.2);" if role == 'species' else "('a':.1,'b':.2);")
        engine = dict(executable_sha256='binary', libraries={'lib': 'library'})
        host = dict(platform='test', processor='cpu', threads=1, environment={}, collector='test')
        def key(method):
            return f.identity(dataset, method, engine, self.recipe, host, 0)
        native, external = key('aioi_DTL'), key('GeneRax_DTL')
        self.recipe['generax_newick_adapter'] = 'safe-unquote-v1'
        self.assertEqual(key('aioi_DTL'), native)
        derived = key('GeneRax_DTL')
        self.assertNotEqual(derived, external)
        for role in ('species', 'initial'):
            self.assertNotEqual(derived['inputs'][role], external['inputs'][role])
            self.assertEqual(derived['input_derivation']['original_inputs'][role], external['inputs'][role])
        self.assertEqual(derived['inputs']['alignment'], external['inputs']['alignment'])
        self.recipe['generax_newick_adapter'] = 'unknown'
        with self.assertRaisesRegex(ValueError, 'Unsupported registered'):
            key('GeneRax_DTL')


class RegisteredReport(unittest.TestCase):
    def test_report_labels_the_registered_models_and_round_ceiling(self):
        result = dict(datasets=2, families=2, common_pairs=0, complete_pairs=0,
                      methods=[], strata={}, comparisons=[])
        base = dict(budget_seconds=60, aioi_total_cap=500000, repetitions=1)
        for models, label in [(['JC'], 'DNA JC'), (['LG+G4+I'], 'AA LG+G4+I'),
                              (['LG+G4+I', 'WAG'], 'AA LG+G4+I, WAG')]:
            report = f.render(dict(base, substitution_models=models,
                                   aioi_max_rounds=100000000), result, Path('/report'))
            self.assertIn(label, report)
            self.assertIn('100000000 rounds/K24', report)
            if models != ['JC']:
                self.assertNotIn('DNA JC', report)
                self.assertIn('登録済み初期木', report)
        self.assertIn('DNA JC', f.render(base, result, Path('/report')))


class LinuxCollector(unittest.TestCase):
    def test_loader_overrides_are_rejected_before_collecting_dependencies(self):
        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp) / 'engine'
            binary.write_bytes(b'fixture')
            with self.assertRaisesRegex(RuntimeError, 'no loader overrides'):
                linux.linux_engine(binary, {'LD_PRELOAD': '/override'})

    @unittest.skipUnless(sys.platform.startswith('linux'), 'GNU time collector integration')
    def test_success_nonzero_and_timeout_stay_distinct(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ)
            for name in ('LD_PRELOAD', 'LD_LIBRARY_PATH'):
                env.pop(name, None)
            for label, code, budget, status in [
                    ('success', 'print(42)', 5, 'success'),
                    ('failed', 'raise SystemExit(4)', 5, 'failed'),
                    ('partial', 'raise SystemExit(6)', 5, 'partial'),
                    ('timeout', 'import time;time.sleep(5)', .1, 'timeout')]:
                folder = Path(tmp) / label
                result = linux.linux_execute([sys.executable, '-c', code], folder,
                                             time.perf_counter() + budget, env)
                self.assertEqual(result['status'], status)
                self.assertTrue((folder / 'command.json').is_file())
                self.assertTrue((folder / 'stdout.log').is_file())
                self.assertTrue((folder / 'stderr.log').is_file())
                if status == 'success':
                    self.assertGreater(result['process_peak_rss_bytes'], 0)
                    self.assertTrue(result['finished_before_deadline'])


class EventReferenceEngine(unittest.TestCase):
    def test_platform_dispatch_keeps_full_collector_contract(self):
        import event_decision_verify as reference
        binary=Path('/fixture/aioi')
        for platform in ('linux','darwin'):
            with self.subTest(platform=platform), patch.object(sys,'platform',platform), \
                    patch.object(linux,'linux_engine',return_value={'loader':'ELF'}) as elf, \
                    patch.object(f,'engine',return_value={'loader':'Mach-O'}) as macho:
                result=reference.reference_engine(binary)
                if platform=='linux':
                    elf.assert_called_once_with(binary,reference.native_environment());macho.assert_not_called()
                    self.assertEqual(result,{'loader':'ELF'})
                else:
                    macho.assert_called_once_with(binary);elf.assert_not_called()
                    self.assertEqual(result,{'loader':'Mach-O'})
        with patch.object(sys,'platform','linux'), patch.object(f,'ENV',{'LD_LIBRARY_PATH':'/python/lib','LD_PRELOAD':'/override','OMP_NUM_THREADS':'1'}):
            self.assertEqual(reference.native_environment(),{'OMP_NUM_THREADS':'1'})
            self.assertIn('LD_LIBRARY_PATH',f.ENV)
        with patch.object(sys,'platform','win32'), self.assertRaises(RuntimeError):
            reference.reference_engine(binary)


if __name__ == '__main__':
    unittest.main(verbosity=2)
