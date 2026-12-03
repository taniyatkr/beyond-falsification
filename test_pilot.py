import unittest
from pilot import generate, evidence, CAUSES
class Tests(unittest.TestCase):
    def test_repeatable(self):
        self.assertEqual(generate('price',42,30),generate('price',42,30))
    def test_marginal(self):
        for c in CAUSES:
            self.assertGreater(evidence(generate(c,20261203),'usage_marginal')[0]['risk_difference'],.15)
    def test_price(self):
        r=generate('price',20261203)
        self.assertTrue(all(abs(x['risk_difference'])<.06 for x in evidence(r,'usage_by_price')))
    def test_support(self):
        r=generate('support',20261203)
        self.assertTrue(all(abs(x['risk_difference'])<.06 for x in evidence(r,'usage_by_support')))
    def test_observational_equivalence(self):
        # Population joint distribution for direct vs unobserved cause.
        p=.35*.8+.65*.15
        for u,pu,phu in [(1,p,.35*.8),(0,1-p,.35*.2)]:
            direct=pu*(.08+.35*phu/pu)
            hidden=.08*pu+.35*phu
            self.assertAlmostEqual(direct,hidden)
if __name__=='__main__': unittest.main()
