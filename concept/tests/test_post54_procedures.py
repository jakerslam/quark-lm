import unittest

from concept.benchmarks.post54_procedures import run


class ProcedureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = run()

    def test_transfer(self):
        for arm, count in [('passive',14), ('active',19)]:
            trials = [r[arm] for n,x in self.data.items() if x and n!='nested'
                      for r in x['cuts'].values()]
            self.assertEqual(len(trials),32)
            passed = [t for t in trials if t['valid']==t['recovered']]
            self.assertEqual(len(passed),count)
            self.assertTrue(all(t['missed']==t['unsafe']==0 for t in passed))

    def test_zero(self):
        row = self.data['square_difference']['cuts']['0']['active']
        self.assertEqual((row['simple'],row['simple_missed']),('g!=0',111))
        self.assertEqual(row['guard'],'s!=a')
        self.assertEqual(self.data['cubic']['cuts']['00']['passive']['guard'],'a!=0')

    def test_reuse(self):
        for path in ('000','001'):
            row = self.data['nested']['cuts'][path]
            for arm in ('active','control','unrelated'):
                self.assertIsNone(row[arm]['program'])
            for arm in ('reuse','larger'):
                self.assertEqual(row[arm]['recovered'],330)
            self.assertLess(row['reuse']['proposals'],row['larger']['proposals'])
