import unittest
from concept.benchmarks import post58_boolean, post58_relations, post58_invariants


class Post58(unittest.TestCase):
    def test_transfer(self):
        for t in post58_relations.run()['trials']:
            arms = t['arms']
            for arm in ('removed','unrelated'):
                self.assertFalse(arms[arm]['properties'])
            p, = arms['transfer']['properties']
            self.assertEqual((p['accepted'],p['rejected']),(40,40))
            for arm in ('all','expanded'):
                self.assertEqual(arms[arm]['properties'],[p])
                self.assertGreater(arms[arm]['tests'],arms['transfer']['tests'])

    def test_invariants(self):
        hits = post58_invariants.run()
        self.assertEqual(len(hits),2)
        for h in hits:
            self.assertEqual(h['group'],(0,2,3))
            for x,pred in h['predictions'].items():
                self.assertEqual(pred,[24//x-h['offset']*x] if x else [])

    def test_logic(self):
        rows = post58_boolean.run()
        for arm,expected in [('original',(18,16,2)),('diverse',(45,43,6))]:
            a = [x for x in rows if x['arm']==arm]
            self.assertEqual((sum(x['accepted'] for x in a),sum(x.get('audit',0) for x in a),
                              sum(len(x['correct']) for x in a)),expected)
        for d,w in zip(rows[2::4],rows[3::4]):
            for k in ('solutions','correct','ops'):
                self.assertEqual(d[k],w[k])
