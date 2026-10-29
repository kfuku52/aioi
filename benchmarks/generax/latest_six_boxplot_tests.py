"""Meaningful zero-denominator and low-DCS selection checks."""
import unittest
from latest_six_boxplots import pooled, selectivity


class MetricsTests(unittest.TestCase):
    def test_selectivity_measures_low_confidence_removal_and_keeps_zeros(self):
        low=dict(signature=[['a'],['b']],confidence=.1)
        high=dict(signature=[['c'],['d']],confidence=.9)
        self.assertAlmostEqual(selectivity([low,high],[high]),.2)
        self.assertAlmostEqual(selectivity([low,high],[low]),-.2)
        self.assertEqual(selectivity([],[]),0)
        self.assertEqual(selectivity([low,high],[]),0)
        self.assertEqual(selectivity([low,high],[low,high]),0)
        self.assertEqual(selectivity([low],[]),0)

    def test_empty_ratios_stay_missing_but_missed_true_events_are_zero(self):
        fields=('TP','FP','FN','true_events','predicted_events','candidate_sites',
                'candidate_negative_sites','candidate_TP','candidate_TN','candidate_FP','FP_outside_candidates')
        empty={name:0 for name in fields}
        result=pooled([dict(events=dict(X=empty))],'X')
        self.assertIsNone(result['ratios']['F1']['value'])
        self.assertIsNone(result['ratios']['precision']['value'])
        self.assertIsNone(result['ratios']['recall']['value'])
        missed=dict(empty,FN=2,true_events=2,candidate_sites=3,candidate_negative_sites=1,candidate_TN=1)
        result=pooled([dict(events=dict(X=missed))],'X')
        self.assertEqual(result['ratios']['recall']['value'],0)
        self.assertEqual(result['ratios']['F1']['value'],0)
        self.assertIsNone(result['ratios']['precision']['value'])
        self.assertEqual(result['ratios']['recall']['denominator'],2)


if __name__=='__main__':
    unittest.main()
