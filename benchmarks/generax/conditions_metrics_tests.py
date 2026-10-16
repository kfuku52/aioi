"""Development-only topology metric checks; no inference runtime dependency."""
import copy
import math
import random
import unittest

from conditions_metrics import _IndexedTree, metrics
from trees import parse, summary, distances, metrics as exact_metrics


def make_tree(labels, ladder=False):
    if len(labels) == 1:
        return labels[0]
    middle = len(labels)-1 if ladder else len(labels)//2
    return '('+make_tree(labels[:middle], ladder)+','+make_tree(labels[middle:], ladder)+')'


def legacy_sampled(truth, estimate):
    a, b = summary(truth), summary(estimate)
    if len(a[0]) <= 40:
        result = exact_metrics(truth, estimate)
        result['quartet_mode'] = 'exact'
        return result
    da, db = distances(truth), distances(estimate)
    labels = sorted(a[0]); rng = random.Random(20261023); wrong = 0; n = 20000
    for _ in range(n):
        x, y, z, w = rng.sample(labels, 4)
        sa = [da[x,y]+da[z,w],da[x,z]+da[y,w],da[x,w]+da[y,z]]
        sb = [db[x,y]+db[z,w],db[x,z]+db[y,w],db[x,w]+db[y,z]]
        wrong += sa.index(min(sa)) != sb.index(min(sb))
    rooted = len(a[1]^b[1]); unrooted = len(a[2]^b[2]); p = wrong/n
    return dict(rooted_rf=rooted, rooted_rf_normalized=rooted/(2*(len(labels)-2)), unrooted_rf=unrooted,
                unrooted_rf_normalized=unrooted/(2*(len(labels)-3)), quartet_error=p, quartets=n,
                quartet_total=math.comb(len(labels),4), quartet_mode='uniform_with_replacement_20000_seed_20261023',
                quartet_MC_standard_error=math.sqrt(p*(1-p)/n), root_correct=a[3]==b[3], topology_exact=unrooted==0,
                rooted_tree_exact=rooted==0)


class MetricTests(unittest.TestCase):
    def test_all_distances_and_clades_against_independent_BFS(self):
        for n in [4,41,64,101]:
            for ladder in [False,True]:
                tree = parse(make_tree(['g'+str(i) for i in range(n)],ladder)+';')
                labels, rooted, splits, root = summary(tree)
                labels = sorted(labels); indexed = _IndexedTree(tree,labels)
                positions = {label:i for i,label in enumerate(labels)}
                def mask(values):
                    return sum(1 << positions[label] for label in values)
                self.assertEqual(indexed.rooted,{mask(v) for v in rooted})
                self.assertEqual(indexed.splits,{mask(v) for v in splits})
                self.assertEqual(indexed.root_split,mask(root))
                for (a,b),distance in distances(tree).items():
                    self.assertEqual(indexed.distance(a,b),distance)

    def test_full_metric_records_and_identical_quartet_samples(self):
        for n in [4,41,64,101]:
            for ladder in [False,True]:
                truth = parse(make_tree(['g'+str(i) for i in range(n)],ladder)+';')
                estimate = copy.deepcopy(truth)
                a,b = [next(node for node in estimate[0] if node['label']==label) for label in ['g0','g'+str(n-1)]]
                a['label'],b['label'] = b['label'],a['label']
                for candidate in [truth,estimate]:
                    self.assertEqual(metrics(truth,candidate),legacy_sampled(truth,candidate))

    def test_ten_thousand_tip_self_and_cross_root_swap(self):
        n = 10000
        truth = parse(make_tree(['g'+str(i) for i in range(n)])+';')
        same = metrics(truth,truth)
        self.assertEqual((same['rooted_rf'],same['unrooted_rf'],same['quartet_error']),(0,0,0))
        estimate = copy.deepcopy(truth)
        tips = [next(i for i,node in enumerate(truth[0]) if node['label']==label) for label in ['g0','g9999']]
        def depth(node):
            value = 0
            while truth[0][node]['parent'] is not None:
                value += 1; node = truth[0][node]['parent']
            return value
        a,b = tips
        estimate[0][a]['label'],estimate[0][b]['label'] = estimate[0][b]['label'],estimate[0][a]['label']
        changed = metrics(truth,estimate)
        self.assertEqual(changed['rooted_rf'],2*(depth(a)+depth(b)-2))
        self.assertEqual(changed['unrooted_rf'],2*(depth(a)+depth(b)-3))
        self.assertFalse(changed['root_correct'])
        self.assertEqual(changed['quartets'],20000)


if __name__=='__main__':
    unittest.main()
