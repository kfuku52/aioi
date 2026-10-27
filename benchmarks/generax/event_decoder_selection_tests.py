import copy
from pathlib import Path
import tempfile
import unittest
import fair_compare as f
from event_decoder_study import select

class Guards(unittest.TestCase):
    def test_stress_recall_cannot_be_masked_by_main_gain(self):
        data=[dict(id='main',regime='DTLX'),dict(id='stress',regime='DCSstress')]
        variants=[dict(name=n,decoder='sampled' if n in ('bad','good') else 'viterbi',penalty=0.,x_beta=1.) for n in ('aioi_DTL','aioi_DTLX_ML','aioi_DTLX_before','bad','good')]
        rows=[]
        for v in variants:
            for d in data:
                events={}
                for kind in ('D','T2','X'):
                    tp=6
                    if v['name']=='bad' and kind=='X':tp=10 if d['id']=='main' else 3
                    if v['name']=='good' and kind=='T2':tp=7
                    events[kind]=dict(TP=tp,FP=2,FN=10-tp,true_events=10,predicted_events=tp+2)
                rows.append(dict(dataset=d['id'],method=v['name'],status='success',events=events,duplications=[]))
        rule=dict(D_recall_margin=.03,X_recall_margin=0.,T2_F1_margin=.02)
        protocol=dict(choices=variants,datasets=data,design=dict(selection=rule,regimes=['DTLX','DCSstress']),engines={})
        with tempfile.TemporaryDirectory() as tmp:
            b=Path(tmp);(b/'calibration/execution').mkdir(parents=True);f.dump(b/'calibration/execution/results.json',rows);f.dump(b/'design.json',protocol['design'])
            select(b,rows,protocol);s=f.read(b/'selection.json')
            self.assertEqual(s['selected']['name'],'good');self.assertTrue(s['qualified_on_calibration'])
            bad=next(x for x in s['candidates'] if x['variant']['name']=='bad')
            self.assertGreater(bad['groups']['DCSstress']['guard_shortfall'],0)

if __name__=='__main__':unittest.main()
