"""Independent count identities, marked-PGF differences and forward X1 sums."""
import math
from pathlib import Path
import sys
import unittest
import numpy as np
from event_counts import CountInside, CountSampler, EVENTS, shape, signature, confidence


class CountTests(unittest.TestCase):
    def test_full_extinct_side_counts_analytic(self):
        # One-species full birth/death trees: D-L = observed tips - 1.
        rates = dict(duplication=.3, transfer=0., loss=.2)
        pd, pl = .3/1.5, .2/1.5
        extra = 2*pd*pl/(1-4*pd*pl)
        for text, n in [('a;', 1), ('(a,b);', 2), ('((a,b),c);', 3)]:
            m = {x: 'A' for x in 'abc'[:n]}
            r = CountInside('A;', m, rates).evaluate(shape(text))['expected']
            self.assertAlmostEqual(r['D'], n-1+(2*n-1)*extra, places=11)
            self.assertAlmostEqual(r['L'], (2*n-1)*extra, places=11)
            self.assertEqual(r['T'], 0)
            self.assertEqual(r['X'], 0)
            variance=CountInside('A;',m,rates).variances(shape(text))
            self.assertAlmostEqual(variance['D'],(2*n-1)*2*pd*pl/(1-4*pd*pl)**2,places=7)
            self.assertAlmostEqual(variance['L'],variance['D'],places=7)

    def test_log_mark_differences(self):
        m = dict(a='A', b='A', c='B', d='C')
        rates = dict(duplication=.15, transfer=.08, loss=.3)
        s, g = '((A,B),C);', shape('((a,c),(b,d));')
        for rho in (1., .6):
            detection = {x: rho for x in 'ABC'}
            base = CountInside(s, m, rates, detection).evaluate(g, .4)
            for j, event in enumerate(EVENTS):
                values = []
                for h in (1e-4, 5e-5):
                    z = np.ones(4); z[j] = math.exp(-h)
                    other = CountInside(s, m, rates, detection, marks=z).evaluate(g, .4)
                    values.append((base['log_unconditional']-other['log_unconditional'])/h)
                self.assertAlmostEqual(2*values[1]-values[0], base['expected'][event], places=6)

    def test_explicit_forward_channel(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'reference'))
        from verify_representative_derivation import channel_histories, trees
        from fractions import Fraction
        m = dict(a='A', b='A', c='B', d='C')
        kernel = CountInside('((A,B),C);', m, dict(duplication=.1, transfer=.05, loss=.2))
        for eta in (Fraction(0), Fraction(1, 5), Fraction(1)):
            summed = {}
            for h in trees(tuple(m)):
                raw = kernel.q @ kernel.inside(h, 0)
                for g, weight, blocks in channel_histories(h, eta):
                    term = raw*float(weight)
                    term[4] += raw[0]*float(weight)*len(blocks)
                    summed[g] = summed.get(g, np.zeros(5)) + term
            for g, expected in summed.items():
                actual = kernel.q @ kernel.inside(g, float(eta))
                np.testing.assert_allclose(actual, expected, rtol=3e-12, atol=1e-18)

    def test_confidence_and_identity(self):
        g = shape('((a,b),(c,d));')
        self.assertEqual(confidence(g, dict(a='A', b='B', c='A', d='C')), 1/3)
        self.assertEqual(signature(g), signature(g[::-1]))
        self.assertNotEqual(signature(g), signature(shape('((a,c),(b,d));')))

    def test_conditional_sampling(self):
        k=CountInside('((A,B),C);',dict(a='A',b='A',c='B',d='C'),
                      dict(duplication=.12,transfer=.08,loss=.2))
        g=shape('((a,c),(b,d));');eta=.4
        sampler=CountSampler(k,g,eta,seed=20261025)
        draws=np.array([sampler.draw() for _ in range(4000)])
        expected=np.array(list(k.evaluate(g,eta)['expected'].values()))
        se=draws.std(axis=0,ddof=1)/math.sqrt(len(draws))
        self.assertTrue(np.all(abs(draws.mean(axis=0)-expected)<6*se+1e-10))

    def test_reject_unsupported_or_inconsistent(self):
        with self.assertRaises(ValueError):
            CountInside('(A,B,C);', {'a':'A'}, dict(duplication=.1, transfer=0, loss=.2))
        with self.assertRaises(ValueError):
            CountInside('A;', {'a':'A'}, dict(duplication=.1, transfer=0, loss=.2)).evaluate(shape('b;'))
        with self.assertRaises(ValueError):
            CountInside('A;', {'a':'A'}, dict(duplication=2., transfer=0, loss=.1))

    def test_nonobservation_does_not_imply_loss(self):
        k=CountInside('(A,B);',{'a':'A'},dict(duplication=.2,transfer=0,loss=0),dict(A=.5,B=.1))
        result=k.evaluate('a')['expected']
        self.assertEqual(result['L'],0.)
        self.assertGreater(result['D'],0.)


if __name__ == '__main__':
    unittest.main()
