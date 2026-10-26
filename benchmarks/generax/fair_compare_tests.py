"""Cache/fairness regressions. Python remains a development-only dependency."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import fair_compare as f


class FairComparisonTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        paths = {}
        for name in ['species', 'mapping', 'alignment', 'initial', 'truth']:
            p = self.root / name
            p.write_text(name)
            paths[name] = str(p)
        self.d = dict(id='test', family='f', suite='DL', sites=100, genes=8, species=8,
                      paths=paths, mapping_link='g S\n', eta_true=0)
        self.cfg = dict(budget_seconds=60, aioi_total_cap=60000, repetitions=1,
                        timing_epoch='test', seed=0, spr_radius=5)
        self.engine = dict(executable_sha256='binary', libraries={'lib': 'library'})
        self.machine = dict(platform='macOS-test', processor='cpu', threads=1,
                            environment=f.OVERRIDES, collector='collector')

    def key(self, method='aioi_DTLX', rep=0):
        return f.identity(self.d, method, self.engine, self.cfg, self.machine, rep)

    def test_all_inference_inputs_invalidate(self):
        before = self.key()
        for name in ['species', 'mapping', 'alignment', 'initial']:
            p = Path(self.d['paths'][name]); old = p.read_text()
            p.write_text(old + 'changed')
            self.assertNotEqual(before, self.key(), name)
            p.write_text(old)

    def test_explicit_dataset_manifest_preserves_default(self):
        folder=(self.root/'source').resolve();folder.mkdir()
        texts={'species.nwk':'(A,B);','initial.nwk':'(a,b);','truth.nwk':'(a,b);',
               'mapping.tsv':'gene\tspecies\na\tA\nb\tB\n','alignment.fasta':'>a\nACGT\n>b\nAGGT\n'}
        for name,text in texts.items():(folder/name).write_text(text)
        record=dict(id='default',family='f',suite='DL',sites=4,genes=2,directory=str(folder),
                    alignment=str(folder/'alignment.fasta'),initial=str(folder/'initial.nwk'),truth=str(folder/'truth.nwk'),eta_true=0)
        f.dump(folder/'datasets.json',[record]);fresh=dict(record,id='fresh');f.dump(folder/'five-datasets.json',[fresh])
        f.dump(folder/'input-sha256.json',{name:f.sha(folder/name) for name in texts})
        cfg=dict(sources=[dict(directory='source',select='all',namespace='test')])
        with patch.object(f,'ROOT',self.root):
            self.assertEqual(f.datasets(cfg)[0]['id'],'test:default')
            cfg['sources'][0]['manifest']='five-datasets.json'
            self.assertEqual(f.datasets(cfg)[0]['id'],'test:fresh')
            cfg['sources'][0]['manifest']='../five-datasets.json'
            with self.assertRaises(ValueError):f.datasets(cfg)

    def relocation_dataset(self, folder, absolute=False):
        family = folder / 'family'
        family.mkdir(parents=True)
        texts = {'species.nwk': '(A,B);', 'initial.nwk': '(a,b);',
                 'truth.nwk': '(a,b);', 'mapping.tsv': 'gene\tspecies\na\tA\nb\tB\n',
                 'alignment.fasta': '>a\nACGT\n>b\nAGGT\n'}
        for name, text in texts.items():
            (family / name).write_text(text)
        directory = family if absolute else Path('family')
        # Omit truth to exercise its default from the already relocated folder.
        record = dict(id='default', family='f', suite='DL', sites=4, genes=2,
                      directory=str(directory), alignment=str(directory / 'alignment.fasta'),
                      initial=str(directory / 'initial.nwk'), eta_true=0)
        f.dump(folder / 'datasets.json', [record])
        f.dump(folder / 'input-sha256.json',
               {'family/' + name: f.sha(family / name) for name in texts})
        return dict(sources=[dict(directory='benchmarks/results/cohort',
                                  select='all', namespace='test')])

    def test_relocation_keeps_ordinary_paths_and_lexical_tails(self):
        base = (self.root / 'ordinary').resolve()
        expected = base / 'family/alignment.fasta'
        for path in ['family/alignment.fasta', expected]:
            self.assertEqual(f.relocated(path, base), expected)
        lexical = base / 'family/../family/alignment.fasta'
        self.assertEqual(f.relocated(lexical, base), lexical)
        outside = (self.root / 'outside.nwk').resolve()
        self.assertEqual(f.relocated(outside, base), outside)

    def test_nested_export_default_truth_relocation_is_idempotent(self):
        root = self.root / 'benchmarks/results/publication/source'
        base = root / 'benchmarks/results/cohort'
        cfg = self.relocation_dataset(base)
        with patch.object(f, 'ROOT', root):
            row = f.datasets(cfg)[0]
            self.assertEqual(Path(row['paths']['truth']), (base / 'family/truth.nwk').resolve())
            for path in row['paths'].values():
                once = f.relocated(path, base)
                self.assertEqual(once, Path(path))
                self.assertEqual(f.relocated(once, base), once)

    def test_symlinked_cohort_relocation_keeps_hash_validation(self):
        base = (self.root / 'benchmarks/results/cohort').resolve()
        cfg = self.relocation_dataset(base, absolute=True)
        root = self.root / 'benchmarks/results/publication/source'
        alias = root / 'benchmarks/results/cohort'
        alias.parent.mkdir(parents=True)
        alias.symlink_to(base, target_is_directory=True)
        with patch.object(f, 'ROOT', root):
            row = f.datasets(cfg)[0]
            for path in row['paths'].values():
                self.assertEqual(Path(path).parent, base / 'family')
                self.assertEqual(f.relocated(path, alias), Path(path))
            alignment = base / 'family/alignment.fasta'
            original = alignment.read_bytes()
            alignment.write_bytes(original + b'changed')
            with self.assertRaisesRegex(ValueError, 'Input mutation'):
                f.datasets(cfg)
            alignment.write_bytes(original)
            alignment.unlink()
            with self.assertRaises(FileNotFoundError):
                f.datasets(cfg)

    def test_historical_nested_relocation_uses_last_cohort_marker(self):
        root = self.root / 'benchmarks/results/publication/source'
        base = root / 'benchmarks/results/cohort'
        with patch.object(f, 'ROOT', root):
            for old in ['/prior/repo/benchmarks/results/cohort/family/truth.nwk',
                        '/prior/repo/benchmarks/results/old-export/source/benchmarks/results/cohort/family/truth.nwk',
                        'saved/benchmarks/results/cohort/family/truth.nwk']:
                expected = base.resolve() / 'family/truth.nwk'
                self.assertEqual(f.relocated(old, base), expected)
                self.assertEqual(f.relocated(expected, base), expected)

    def test_external_file_link_preserves_registered_bytes(self):
        base = (self.root / 'cohort').resolve()
        cfg = self.relocation_dataset(base, absolute=True)
        cfg['sources'][0]['directory'] = 'cohort'
        alignment = base / 'family/alignment.fasta'
        original = alignment.read_bytes()
        external = self.root / 'shared/alignment.fasta'
        external.parent.mkdir()
        external.write_bytes(original)
        alignment.unlink()
        alignment.symlink_to(external.resolve())
        with patch.object(f, 'ROOT', self.root):
            row = f.datasets(cfg)[0]
            self.assertEqual(Path(row['paths']['alignment']), alignment)
            self.assertTrue(Path(row['paths']['alignment']).is_symlink())
            external.write_bytes(original + b'changed')
            with self.assertRaisesRegex(ValueError, 'Input mutation'):
                f.datasets(cfg)
            external.unlink()
            with self.assertRaises(FileNotFoundError):
                f.datasets(cfg)

    def test_registered_source_alias_outside_root_keeps_absolute_paths(self):
        base = (self.root / 'shared-cohort').resolve()
        cfg = self.relocation_dataset(base, absolute=True)
        alias = self.root / 'cohort-alias'
        alias.symlink_to(base, target_is_directory=True)
        cfg['sources'][0]['directory'] = str(alias)
        root = self.root / 'export'
        root.mkdir()
        with patch.object(f, 'ROOT', root):
            row = f.datasets(cfg)[0]
            for path in row['paths'].values():
                self.assertEqual(Path(path).parent, base / 'family')
            alias_path = alias / 'family/alignment.fasta'
            self.assertEqual(f.relocated(alias_path, base), base / 'family/alignment.fasta')

    def test_truth_and_aliases_do_not_invalidate_inference(self):
        before = self.key()
        Path(self.d['paths']['truth']).write_text('different truth')
        self.d.update(id='renamed', family='renamed-family', eta_true=.3)
        self.assertEqual(before, self.key())

    def test_content_preserving_relocation(self):
        before = self.key()
        other = self.root / 'other'; other.mkdir()
        for name, path in self.d['paths'].items():
            p = other / name; p.write_bytes(Path(path).read_bytes())
            self.d['paths'][name] = str(p)
        self.assertEqual(before, self.key())

    def test_native_cap_does_not_invalidate_generax(self):
        before = self.key('GeneRax_DTL')
        self.cfg['aioi_total_cap'] = 500000
        self.assertEqual(before, self.key('GeneRax_DTL'))

    def test_generated_family_configuration_is_in_key(self):
        before = self.key('GeneRax_DTL')
        with patch.object(f, 'families_text', return_value='changed configuration'):
            self.assertNotEqual(before, self.key('GeneRax_DTL'))

    def test_prior_config_cache_upgrade_verifies_all_bytes(self):
        key = self.key('GeneRax_DTL')
        previous = dict(key); del previous['families_config']
        old = self.root / f.digest(previous); old.mkdir()
        cfg = old / 'input-config'; cfg.mkdir()
        args = f.command(self.d, 'GeneRax_DTL', Path('/binary'), self.cfg, old)
        (cfg / 'families.txt').write_text(f.families_text(self.d, '/external/map'))
        (cfg / 'mapping.link').write_text(self.d['mapping_link'])
        f.dump(old / 'command.json', args)
        f.seal(old, previous, dict(status='success'), dict(kind='measured'))
        destination = self.root / f.digest(key)
        original = (old / 'cache-entry.json').read_bytes()
        self.assertTrue(f.prior_config_cache_import(self.d, key, destination, self.cfg))
        self.assertEqual((old / 'cache-entry.json').read_bytes(), original)
        self.assertEqual(f.cached(destination, key)['key'], f.digest(key))
        (cfg / 'families.txt').write_text('different')
        with self.assertRaises(ValueError):
            f.prior_config_cache_import(self.d, key, self.root/'another', self.cfg)

    def test_loader_environment_changes_measurement_identity(self):
        with patch.object(f.subprocess, 'check_output', return_value='cpu\n'), patch.object(f.platform, 'system', return_value='Darwin'), patch.object(f.platform, 'platform', return_value='macOS-fixture'):
            with patch.object(f, 'ENV', dict(f.OVERRIDES)):
                ordinary = f.host()
            with patch.object(f, 'ENV', dict(f.OVERRIDES, DYLD_LIBRARY_PATH='/different')):
                overridden = f.host()
        self.assertNotEqual(ordinary, overridden)
        self.assertEqual(overridden['environment']['DYLD_LIBRARY_PATH'], '/different')

    def test_method_adapters_and_extra_outputs(self):
        for method in f.METHODS:
            args = f.command(self.d, method, Path('/binary'), self.cfg, self.root)
            if method.startswith('aioi'):
                self.assertEqual(args[args.index('--reconciliation')+1], method.split('_')[1])
                self.assertEqual('--x-rate' in args, method == 'aioi_DTLX')
                self.assertEqual(args[args.index('--root-support')+1], 'off')
            else:
                self.assertEqual(args[args.index('--rec-model')+1], 'Undated'+method.split('_')[1])
                self.assertIn('--do-not-reconcile', args)

    def test_settings_engine_library_host_and_repeat_invalidate(self):
        before = self.key()
        for key, value in [('budget_seconds', 2), ('aioi_total_cap', 4096), ('seed', 1),
                           ('spr_radius', 3), ('timing_epoch', 'fresh')]:
            old = self.cfg[key]; self.cfg[key] = value
            self.assertNotEqual(before, self.key(), key)
            self.cfg[key] = old
        for key, value in [('executable_sha256', 'new'), ('libraries', {'lib': 'new'})]:
            old = self.engine[key]; self.engine[key] = value
            self.assertNotEqual(before, self.key(), key)
            self.engine[key] = old
        for key in self.machine:
            old = self.machine[key]; self.machine[key] = 'different'
            self.assertNotEqual(before, self.key(), key)
            self.machine[key] = old
        self.assertNotEqual(before, self.key(rep=1))
        for method in f.METHODS:
            self.assertEqual(self.key(method)['method'], method)
        self.assertEqual(len({f.digest(self.key(m)) for m in f.METHODS}), 5)

    def test_output_inventory_fail_closed(self):
        folder = self.root / 'cache'; folder.mkdir()
        (folder / 'tree').write_text('tree')
        key = self.key(); f.seal(folder, key, dict(status='success'), dict(kind='measured'))
        self.assertEqual(f.cached(folder, key)['key'], f.digest(key))
        (folder / 'tree').write_text('tampered')
        with self.assertRaises(ValueError): f.cached(folder, key)
        (folder / 'tree').write_text('tree'); (folder / 'added').write_text('extra')
        with self.assertRaises(ValueError): f.cached(folder, key)
        (folder / 'added').unlink(); (folder / 'tree').unlink()
        with self.assertRaises(ValueError): f.cached(folder, key)
        with self.assertRaises(ValueError): f.cached(folder, self.key(rep=1))

    def test_lock_refuses_concurrent_writer(self):
        base = self.root / 'lock'
        with f.cache_lock(base):
            with self.assertRaises(FileExistsError):
                with f.cache_lock(base): pass
        self.assertFalse((base / 'writer.lock').exists())

    def test_common_denominator_and_family_weighting(self):
        data = [dict(id='a', family='A', suite='DL'), dict(id='b', family='A', suite='DL'),
                dict(id='c', family='B', suite='DL'), dict(id='missing', family='C', suite='DL')]
        rows = []
        for d in data:
            for method in f.METHODS:
                missing = d['id'] == 'missing' and method == 'GeneRax_DL'
                rows.append(dict(dataset=d['id'], family=d['family'], suite='DL', method=method,
                                 repetition=0, status='missing' if missing else 'partial' if d['id']=='b' else 'success',
                                 metrics=None if missing else dict(unrooted_rf_normalized=1 if d['id']=='c' else 0),
                                 reused=False, eta_absolute_error=None, wall_seconds=1, process_peak_rss_bytes=42))
        result = f.aggregate(rows, data)
        self.assertEqual(result['common_pairs'], 3)
        self.assertEqual(result['complete_pairs'], 2)
        self.assertEqual(len(result['methods']), 5)
        for r in result['methods']:
            self.assertEqual(r['unrooted_rf_normalized'], .5)
            self.assertIsNone(r['eta_absolute_error'])

    def test_missing_all_methods_still_has_five_rows(self):
        result = f.aggregate([], [dict(id='a', family='a', suite='DL')])
        self.assertEqual(len(result['methods']), 5)
        self.assertTrue(all(r['unrooted_rf_normalized'] is None for r in result['methods']))

    def test_late_and_timeout_results_never_scored(self):
        for status in ['success', 'partial', 'timeout']:
            entry = dict(key='key', provenance={}, measurement=dict(status=status, finished_before_deadline=False))
            with patch.object(f, 'outputs', side_effect=AssertionError('must not read output')):
                r = f.row(self.d, 'aioi_DTLX', 0, self.root, entry, self.cfg, False)
            self.assertIsNone(r['metrics'])
            self.assertEqual(r['status'], 'timeout' if status == 'timeout' else 'late-output')

    def test_legacy_reuse_refuses_unknown_epoch(self):
        self.d['id'] = 'inside:test'
        self.assertFalse(f.legacy_import(self.d, self.key(), self.root/'never', self.cfg, self.machine))


if __name__ == '__main__':
    unittest.main(verbosity=2)
