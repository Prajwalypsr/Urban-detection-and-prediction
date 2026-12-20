import unittest
import numpy as np
import review
class Edges(unittest.TestCase):
    def test_rank_matches_stable_reference(self):
        rng=np.random.default_rng(71)
        for n in [1,2,17,101,1000]:
            for values in [rng.integers(0,5,n).astype('float32'),rng.random(n),np.ones(n,dtype=np.uint8)]:
                perm=np.random.default_rng(431).permutation(n)
                expected=perm[np.argsort(-values.astype(float)[perm],kind='stable')]
                for k in {1,max(1,n//2),n}:
                    np.testing.assert_array_equal(review.top(values,k),expected[:k])
    def test_invalid_rank(self):
        for s,k in [([],1),([.5],0),([.5],2),([float('nan')],1),([[.3]],1),([.3],True)]:
            with self.assertRaises(ValueError):review.top(s,k)
    def test_invalid_metrics(self):
        for s,y in [([.2,.8],[0]),([.2,.8],[0,2]),([.2,1.1],[0,1]),([.2,float('inf')],[0,1]),([.2,.8],[1,1]),([[.2,.8]],[0,1])]:
            with self.assertRaises(ValueError):review.evaluate(s,y)
    def test_ties_and_budgets(self):
        m=review.evaluate(np.full(10,.5),np.arange(10)%2)
        self.assertAlmostEqual(m['ap'],.5)
        for v in m['budget'].values():
            self.assertEqual(v['hits']+v['false'],v['flagged'])
            self.assertEqual(v['hits']+v['missed'],5)
if __name__=='__main__':unittest.main(verbosity=2)
