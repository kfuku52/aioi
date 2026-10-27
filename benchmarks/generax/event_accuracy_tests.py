import unittest
from event_accuracy import *


class AccuracyTests(unittest.TestCase):
    def test_location_direction_and_duplicate_counts(self):
        u=Universe('(A,B);',shape('(a,b);'))
        truth=[key((('a',),('b',),('A',),('B',)))]
        reverse=[key((('b',),('a',),('A',),('B',)))]
        result=score(truth,reverse,u,'T',1)
        self.assertEqual((result['TP'],result['FP'],result['FN']),(0,1,1))
        result=score(truth*2,truth,u,'T',1)
        self.assertEqual((result['TP'],result['FP'],result['FN']),(1,0,1))

    def test_outside_universe_fp_not_hidden(self):
        u=Universe('((A,B),C);',shape('((a,b),c);'))
        wrong=key(((("a","c"),("b",)),('A',)))
        result=score([], [wrong],u,'D',2)
        self.assertEqual(result['FP'],1);self.assertEqual(result['FP_outside_candidates'],1)
        self.assertEqual(result['precision'],0);self.assertEqual(result['candidate_FPR'],0)
        self.assertIsNone(result['recall'])

    def test_true_different_species_is_not_correct_event(self):
        u=Universe('(A,B);',shape('(a,b);'))
        a=key(((('a',),('b',)),('A',)));b=key(((('a',),('b',)),('B',)))
        result=score([a],[b],u,'D',1)
        self.assertEqual((result['TP'],result['FP'],result['FN']),(0,1,1))

    def test_x_alternative_distinguishes_same_edge(self):
        u=Universe('((A,B),C);',shape('((a,b),c);'))
        a=key((('a','b','c'),('a','b'),('a','c'),('b',)))
        b=key((('a','b','c'),('a','b'),('b','c'),('a',)))
        self.assertTrue(u.contains('X',a));self.assertTrue(u.contains('X',b));self.assertEqual(u.sizes['X'],2)
        result=score([a],[b],u,'X',2);self.assertEqual(result['candidate_FPR'],1)

    def test_common_frontier_excludes_analytically_hidden_forks(self):
        import copy
        ids={v:k for k,v in species_clades('(A,B);').items()};sa,sb=ids[('A',)],ids[('B',)]
        ev=[dict(event='D',species_node=sa,observed_genes=['a'],children=[1,2]),
            dict(event='leaf',species_node=sa,observed_genes=['a'],children=[]),
            dict(event='L',species_node=sa,observed_genes=[],children=[])]
        result=truth_events('(A,B);',dict(events=ev),[])
        self.assertFalse(result['D']);self.assertFalse(result['Lobs'])
        donor=copy.deepcopy(ev);donor[0].update(event='T',recipient=sb);donor[2]['species_node']=sb
        result=truth_events('(A,B);',dict(events=donor),[])
        self.assertFalse(result['T']);self.assertFalse(result['Lobs'])
        incoming=copy.deepcopy(donor);incoming[1]['observed_genes']=[];incoming[2]['observed_genes']=['a']
        result=truth_events('(A,B);',dict(events=incoming),[])
        self.assertEqual(result['T'],[key(((),('a',),('A',),('B',)))])
        self.assertEqual(result['Lobs'],[key((('a',),('A',)))])
        self.assertFalse(result['T2'])

    def test_speciation_frontier_and_transfer_universe(self):
        ids={v:k for k,v in species_clades('(A,B);').items()}
        ev=[dict(event='S',species_node=ids[('A','B')],observed_genes=['a'],children=[1,2]),
            dict(event='leaf',species_node=ids[('A',)],observed_genes=['a'],children=[]),
            dict(event='L',species_node=ids[('B',)],observed_genes=[],children=[])]
        result=truth_events('(A,B);',dict(events=ev),[])
        self.assertEqual(result['Lobs'],[key((('a',),('B',)))])
        u=Universe('(A,B);',shape('(a,b);'))
        self.assertTrue(u.contains('T',key(((),('b',),('A',),('B',)))))
        self.assertFalse(u.contains('T',key((('a',),(),('A',),('B',)))))


if __name__=='__main__':unittest.main()
