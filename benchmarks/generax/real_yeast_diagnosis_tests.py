"""Known-tree checks and optional24-run pilot format/decoder integration."""
import gzip
import json
from pathlib import Path
import sys
import unittest

from real_yeast_diagnose import self_test,document_tree,clades,native_orthologs,generax_orthologs,rooted_lca,score_pairs
from real_yeast_metrics import common_G,rf
from rf_power_dcs_inputs import reconciled_G


class DiagnosisTests(unittest.TestCase):
    def test_known_copy_tree_vs_discordant_gene_tree(self):self_test()

    def test_explicit_duplication_changes_ortholog_pairs(self):
        mapping=dict(a='A',b='B',c='A',d='B');tracks=dict(a=1,b=1,c=2,d=2);species='(A,B);'
        pairs,d,l=rooted_lca('((a,b),(c,d));',mapping,species)
        result=score_pairs(pairs,mapping,tracks)
        self.assertEqual((d,l),(1,0));self.assertEqual(result['F1'],1);self.assertEqual(result['TN'],2)

    def test_native_speciation_decoder_does_not_relabel_transfer(self):
        tree=dict(id='H',root='r',nodes=[dict(id='r',label='',children=['a','b']),dict(id='a',label='a',children=[]),dict(id='b',label='b',children=[])])
        event=dict(type='transfer',lower_node='r',annotations=dict(observed_arity=2,ordered_gene_children=['a','b']))
        document=dict(trees=[tree],reconciliations=[dict(events=[event])]);mapping=dict(a='A',b='B')
        self.assertEqual(native_orthologs(document,mapping),set())
        event['type']='speciation';self.assertEqual(native_orthologs(document,mapping),{('a','b')})


def pilot(path):
    rows=json.loads(gzip.decompress(path.read_bytes()));assert len(rows)==24
    for r in rows:
        mapping=r['reference']['mapping'];tracks=r['reference']['tracks'];files=r['files']
        if r['method'].startswith('aioi'):
            doc=json.loads(files['aioi.run.json']);h=document_tree(next(t for t in doc['outputs']['reconciliation_document']['trees'] if t['id']=='H'))
            assert clades(h)==clades(doc['outputs']['latent_tree']);g=files['aioi.gene_tree.nwk']
            pairs=native_orthologs(doc['outputs']['reconciliation_document'],mapping)
        else:
            xml=files['generax/reconciliations/family_reconciliated.xml'];g=reconciled_G(xml);h=g
            assert rf(g,files['generax/results/family/geneTree.newick'])==0
            pairs=generax_orthologs(xml,mapping)
        score_pairs(pairs,mapping,tracks)
        for text in (g,h):
            common=common_G(text,mapping,r['species']);pairs,d,l=rooted_lca(common['text'],mapping,r['species'])
            assert pairs==common['orth'] and (d,l)==(common['D'],common['L'])
    print('24 pilot runs: format/decoder integration passed; not used for model selection')


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--pilot':pilot(Path(sys.argv[2]))
    else:unittest.main()
