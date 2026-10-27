"""Guard against selecting a high-T2 candidate that sacrifices D/X recall."""
import contextlib
import io
from pathlib import Path
import tempfile
import unittest
import fair_compare as f
from event_improvement_analysis import select


class SelectionTests(unittest.TestCase):
    def trial(self, candidate_x):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);(base/'calibration/execution').mkdir(parents=True)
            f.dump(base/'calibration/execution/results.json',[]);f.dump(base/'design.json',{})
            choices=[dict(name='aioi_DTLX_before',mode='off',penalty=0),
                     dict(name='bad',mode='conditional',penalty=0),
                     dict(name='good',mode='marginal',penalty=1),
                     dict(name='ineligible',mode='off',penalty=0)]
            def row(name,t,x):
                events={k:dict(TP=n,FP=0,FN=10-n,true_events=10,predicted_events=n) for k,n in [('D',10),('T2',t),('X',x)]}
                return dict(dataset='one',status='success',method=name,events=events)
            rows=[row('aioi_DTLX_before',5,10),row('bad',10,1),row('good',9,candidate_x),row('ineligible',10,10)]
            protocol=dict(choices=choices,datasets=[{}],engines={},design=dict(selection=dict(eligible_modes=['conditional','marginal'],
                minimum_completion=.95,D_recall_margin=.03,X_recall_margin=.05)))
            with contextlib.redirect_stdout(io.StringIO()):select(base,rows,protocol)
            return f.read(base/'selection.json')

    def test_recall_guard_precedes_T2(self):
        result=self.trial(10)
        self.assertEqual(result['selected']['name'],'good')
        self.assertTrue(result['qualified_on_calibration'])

    def test_failed_guard_is_labelled_without_DTL_fallback(self):
        result=self.trial(8)
        self.assertEqual(result['selected']['name'],'good')
        self.assertFalse(result['qualified_on_calibration'])


if __name__=='__main__':unittest.main()
