"""Check paired, stratified inference and undefined event denominators."""
from collections import Counter
import unittest
import numpy as np
from rf_power_analyze import bootstrap_indices, covariance, pooled


class AnalysisTests(unittest.TestCase):
    def test_bootstrap_preserves_strata_and_shared_family_pairs(self):
        families=['a','b','c','d'];strata=dict(a=('g1','DL'),b=('g1','DL'),c=('g2','X'),d=('g2','X'))
        ix=bootstrap_indices(families,strata,np.random.default_rng(12),1000)
        for draw in ix:self.assertEqual(Counter(strata[families[i]] for i in draw),Counter(strata.values()))
        before=np.array([.1,.2,.3,.4]);after=before-.05
        np.testing.assert_allclose((after[ix]-before[ix]).mean(axis=1),-.05)

    def test_low_confidence_removal_has_positive_selectivity(self):
        baseline=[dict(signature=['a'],confidence=0.),dict(signature=['b'],confidence=1.)]
        self.assertGreater(covariance(baseline,[baseline[1]]),0)
        self.assertEqual(covariance(baseline,[]),0)
        self.assertEqual(covariance([],[]),0)

    def test_pooling_uses_event_counts_and_preserves_undefined(self):
        def row(tp,fp,fn):
            return dict(events=dict(D=dict(TP=tp,FP=fp,FN=fn,true_events=tp+fn,predicted_events=tp+fp,candidate_sites=100,candidate_negative_sites=100-tp-fn,candidate_TP=tp,candidate_TN=100-tp-fn-fp,candidate_FP=fp,FP_outside_candidates=0)))
        r=pooled([row(1,0,0),row(0,0,9)],'D')
        self.assertEqual(r['recall'],.1);self.assertEqual(r['precision'],1.)
        r=pooled([row(0,0,0)],'D')
        self.assertIsNone(r['F1']);self.assertIsNone(r['recall']);self.assertIsNone(r['precision'])


if __name__=='__main__':unittest.main()
