"""Cache and missing-value invariants for the six-model refresh."""
import copy
import unittest
from pathlib import Path

import fair_compare as f
from latest_six_refresh import DEFAULT_SOURCE, check_reused, engine_matches


class ReuseTests(unittest.TestCase):
    def test_only_known_descriptive_annotation_can_differ(self):
        actual = dict(available=True, path='/engine', executable_sha256='a', libraries={'lib': 'b'})
        recorded = dict(actual, loader_policy='actual_macos_LC_RPATH_and_core_relative_CPU_plugin')
        self.assertTrue(engine_matches(actual, recorded))
        for changed in (dict(actual, executable_sha256='c'), dict(actual, libraries={}), dict(actual, path='/other')):
            self.assertFalse(engine_matches(changed, recorded))
        self.assertFalse(engine_matches(actual, dict(recorded, loader_policy='unknown')))
        self.assertFalse(engine_matches(actual, dict(recorded, unknown='field')))

    @unittest.skipUnless((DEFAULT_SOURCE / 'results.json').exists(), 'requires preserved local benchmark cache')
    def test_historical_key_inventory_and_input_tampering_rejected(self):
        protocol = f.read(DEFAULT_SOURCE / 'protocol.json')
        row = next(r for r in f.read(DEFAULT_SOURCE / 'results.json') if r['method'] == 'GeneRax_DTL')
        d = next(d for d in protocol['datasets'] if d['id'] == row['dataset'])
        engine, cfg = protocol['engines']['GeneRax'], protocol['config']
        check_reused(row, d, engine, cfg)
        for mutate in ('key', 'inventory', 'input', 'command'):
            changed = copy.deepcopy(row)
            if mutate == 'key':
                changed['key_sha256'] = 'wrong'
            elif mutate == 'inventory':
                changed['inventory']['stdout.log'] = 'wrong'
            elif mutate == 'input':
                changed['key']['inputs']['alignment'] = 'wrong'
                changed['key_sha256'] = f.digest(changed['key'])
            else:
                changed['key']['command'] += ['--unexpected']
                changed['key_sha256'] = f.digest(changed['key'])
            with self.subTest(mutate=mutate), self.assertRaises(ValueError):
                check_reused(changed, d, engine, cfg)


if __name__ == '__main__':
    unittest.main()
