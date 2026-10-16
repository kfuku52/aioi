"""Development-only failed-row/verified-source regressions; no inference."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import export_history_comparison as e
import fair_compare as f


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)

    def row(self,status='success'):
        return dict(dataset='test',repetition=0,method='GeneRax_DL',status=status)

    def export(self,rows):
        path=self.root/'results.json';path.write_text(json.dumps(rows));return json.loads(e.export(path,'test',0,self.root/'history',Path('/unused-native'),{},60).read_text())

    def sealed(self):
        folder=self.root/'cache';folder.mkdir();tree=folder/'generax/results/family/geneTree.newick';tree.parent.mkdir(parents=True);tree.write_text('(a,b);')
        identity=dict(method='GeneRax_DL',repetition=0);f.seal(folder,identity,dict(status='success',finished_before_deadline=True),{})
        return dict(self.row(),folder=str(folder),key=f.digest(identity),tree_path=str(tree),tree_sha256=e.sha(tree)),tree

    def test_all_failure_classes_remain_visible(self):
        statuses=('cache-error','output-error','late-output','unavailable','missing')
        result=self.export([dict(self.row(status),method=method,error='preserved error') for method,status in zip(e.METHODS,statuses)])
        self.assertEqual([p['inference_status'] for p in result['panels']],['failed','failed','timeout','missing','missing'])
        self.assertEqual(len(result['panels']),5);self.assertTrue(all(p['document'] is None for p in result['panels']))
        self.assertEqual(result['panels'][0]['annotations']['benchmark_status'],'cache-error')

    def test_corrupt_cache_does_not_erase_other_panels(self):
        row,tree=self.sealed();tree.write_text('(mutated,tree);');result=self.export([row])
        self.assertEqual(result['panels'][0]['inference_status'],'failed');self.assertIn('cache_verification_error',result['panels'][0]['annotations']);self.assertEqual(len(result['panels']),5)

    def test_redirected_tree_and_method_relabel_are_rejected(self):
        for mutation in ('redirect','method'):
            with self.subTest(mutation=mutation):
                # Each subcase owns its own fixture/output transaction.
                self.root=self.root/mutation;self.root.mkdir();row,tree=self.sealed()
                if mutation=='redirect':
                    other=self.root/'unrelated.nwk';other.write_text('(different,tree);');row.update(tree_path=str(other),tree_sha256=e.sha(other))
                else:row['method']='GeneRax_DTL'
                result=self.export([row]);panel=next(p for p in result['panels'] if p['id']==row['method']);self.assertEqual(panel['inference_status'],'failed');self.assertIsNone(panel['document'])

    def test_immutable_cache_cannot_be_export_destination(self):
        row,tree=self.sealed();path=self.root/'results.json';path.write_text(json.dumps([row]));out=Path(row['folder'])/'new-history'
        with self.assertRaisesRegex(ValueError,'immutable'):e.export(path,'test',0,out,Path('/unused-native'),{},60)
        self.assertFalse(out.exists())

    def test_native_unsupported_is_not_reported_as_an_inference_failure(self):
        folder=self.root/'native-cache';folder.mkdir();identity=dict(method='aioi_DL',repetition=0);f.seal(folder,identity,dict(status='success',finished_before_deadline=True),{})
        binary=self.root/'native-fixture';binary.write_text('Mocked process boundary, never executed')
        path=self.root/'results.json';path.write_text(json.dumps([dict(self.row(),method='aioi_DL',folder=str(folder),key=f.digest(identity))]))
        with patch.object(e.subprocess,'run',return_value=SimpleNamespace(returncode=3,stdout='',stderr='unsupported')):
            result=json.loads(e.export(path,'test',0,self.root/'history',binary,{},60).read_text())
        panel=next(p for p in result['panels'] if p['id']=='aioi_DL');self.assertEqual(panel['inference_status'],'success');self.assertEqual(panel['history_status'],'unsupported')

    def test_verified_gene_tree_is_retained_with_missing_history(self):
        row,tree=self.sealed();result=self.export([row]);panel=result['panels'][0];self.assertEqual(panel['inference_status'],'success');self.assertEqual(panel['history_status'],'missing');self.assertEqual((self.root/'history'/panel['document']).read_bytes(),tree.read_bytes())


if __name__=='__main__':unittest.main()
