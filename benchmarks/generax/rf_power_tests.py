"""Independent simulator projection, RF and execution-order invariants."""
from collections import Counter
import unittest
from unittest.mock import patch
from tralda.datastructures import Tree,TreeNode
from event_accuracy import truth_events
from rf_power_generate import finite_history,rf


class PowerTests(unittest.TestCase):
    def species(self):
        root=TreeNode(label=3);root.add_child(TreeNode(label=1));root.add_child(TreeNode(label=2))
        return Tree(root)

    def test_external_transfer_orientation_does_not_follow_child_order(self):
        root=TreeNode(label=10,event='H',reconc=(3,1),dist=0.)
        root.add_child(TreeNode(label=12,event='S',reconc=2,dist=.2,transferred=1))
        root.add_child(TreeNode(label=11,event='S',reconc=1,dist=.2,transferred=0))
        with patch('rf_power_generate.te.dated_gene_tree',return_value=Tree(root)):
            h,events,mapping,origin=finite_history(self.species(),'(S1:1,S2:1);',dict(duplication=0.,transfer=.2,loss=0.))
        self.assertEqual(mapping,dict(g000='S1',g001='S2'))
        truth=truth_events('(S1:1,S2:1);',dict(events=events),[])
        self.assertEqual(len(truth['T2']),1)
        self.assertIn('g000',truth['T2'][0]);self.assertLess(truth['T2'][0].index('g000'),truth['T2'][0].index('g001'))
        self.assertEqual(events[events[0]['children'][1]]['species_node'],events[0]['recipient'])

    def test_external_loss_projection_preserves_truth_frontier(self):
        root=TreeNode(label=10,event='S',reconc=3,dist=0.)
        root.add_child(TreeNode(label=11,event='S',reconc=1,dist=.2,transferred=0))
        root.add_child(TreeNode(label=12,event='L',reconc=(3,2),dist=.1,transferred=0))
        with patch('rf_power_generate.te.dated_gene_tree',return_value=Tree(root)):
            h,events,mapping,origin=finite_history(self.species(),'(S1:1,S2:1);',dict(duplication=0.,transfer=0.,loss=.2))
        self.assertEqual(h['label'],'g000');self.assertEqual(len(truth_events('(S1:1,S2:1);',dict(events=events),[])['Lobs']),1)

    def test_unrooted_RF_and_different_topology(self):
        self.assertEqual(rf('((a,b),(c,d));','(a,(b,(c,d)));')['raw'],0)
        self.assertEqual(rf('((a,b),(c,d));','((a,c),(b,d));'),dict(raw=2,normalized=1.))

    def test_each_family_covers_every_method_position_across_profiles(self):
        for family_index in range(12):
            for method in range(6):
                positions=Counter((method-(family_index+level*3+rep))%6 for level in range(2) for rep in range(3))
                self.assertEqual(positions,Counter(range(6)))


if __name__=='__main__':unittest.main()
