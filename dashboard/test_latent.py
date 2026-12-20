"""Unit checks independent of the production replay."""
import unittest,torch as t,numpy as np
import latent as m
from sklearn.metrics import average_precision_score
class Checks(unittest.TestCase):
    def test_calendar(self):
        for y in range(2019,2026):
            self.assertEqual(max(m.train_years(y))+2,y)
            history={i:i for i in range(2015,y+1)}
            self.assertEqual(m.inputs((history,history,history,None),y),(y-2,y-1,y,y-2,y,y,None))
        self.assertEqual(m.train_years(2025),list(range(2017,2024)))
        self.assertRaises(ValueError,m.train_years,2018)
    def test_masked_loss(self):
        p=t.randn(1,2,4,4,requires_grad=True)
        a=t.zeros(1,4,4)
        a[:,1,:]=-1
        m.lossfn(p,a).backward()
        self.assertEqual(p.grad[:,:,1].abs().sum(),0)
        self.assertGreater(p.grad[:,:,0].abs().sum(),0)
        self.assertEqual(m.lossfn(p,-t.ones_like(a)),0)
    def test_context(self):
        t.manual_seed(17)
        net=m.SpatialGRU().eval()
        x=t.randn(1,48,64,64)
        full=net(x)
        cropped=net(x[:,:,6:58,6:58])
        t.testing.assert_close(full[:,:,16:48,16:48],cropped[:,:,10:42,10:42],atol=1e-5,rtol=1e-5)
        altered=x.clone()
        altered[:,:8]=0
        self.assertGreater((full-net(altered)).abs().max(),0)
        self.assertLess(7+5,17)
    def test_spatial(self):
        ids=np.arange(0,m.g.H*m.g.W,19)
        train,test=m.g.split(ids)
        self.assertFalse((train&test).any())
        def blocks(a):
            r,c=np.divmod(a,m.g.W)
            return set(zip(r//192,c//192))
        self.assertFalse(blocks(ids[train])&blocks(ids[test]))
    def test_ap(self):
        z=np.array([1,0,1,0,0,1,0])
        s=np.array([.5,.5,.3,.1,.2,.7,.9])
        self.assertAlmostEqual(m.review.evaluate(s,z)['ap'],average_precision_score(z,s))
    def test_gate(self):
        def score(v):return {'ap':v,'budget':{'10':{'precision':v}}}
        record={k:{str(y):{'XGBoost':score(.4),m.NAME:score(.43)} for y in range(2021,2027)} for k in ('years','spatial')}
        self.assertTrue(m.gate(record))
        record['spatial']['2026'][m.NAME]['budget']['10']['precision']=.4
        self.assertFalse(m.gate(record))
        record['spatial']['2026'][m.NAME]=score(.43)
        record['years']['2025'][m.NAME]['ap']=.39
        self.assertFalse(m.gate(record))
if __name__=='__main__':unittest.main(verbosity=2)
