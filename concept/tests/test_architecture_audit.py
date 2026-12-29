import unittest
from fractions import Fraction
from tempfile import TemporaryDirectory

import torch

from concept.architecture.unified import UnifiedQuarkConceptModel
from concept.connectivity.edges import TypedEdge
from concept.ontology.registry import build_genesis_registry
from concept.ontology.schema import RelationType, Rule
from concept.representations.resolution import SemanticResolver
from concept.tokens.anti_unify import ExprNode as E
from concept.world.knowledge_engine import (ExactQty, MultiDomainKnowledgeEngine,
                                            PrincipleInput, PrincipleSpec)


def principle(pid, output, source, via=None, cost=1):
    return PrincipleSpec(pid, 'probe', output, 'm', (PrincipleInput(source,'m',via),),
                         expr=E('VAR',(source,)), cost=cost)


class Audit(unittest.TestCase):
    def setUp(self):
        self.engine = MultiDomainKnowledgeEngine()
        self.engine.add_entity('item', {'x':ExactQty(Fraction(1),'m'),'y':ExactQty(Fraction(2),'m')})

    def test_cache_context(self):
        r = build_genesis_registry()
        r.add_rule(Rule('probe','probe',('a,b',),consequence_primitive='result'))
        uid = 'concept:basketball'
        r.derive_for_concept(uid,{'a','b'})
        self.assertIn('probe',[f.rule_id for f in r.derive_for_concept(uid,{'a,b'})])

    def test_cache_mutation(self):
        r = build_genesis_registry()
        facts = r.derive_for_concept('concept:basketball')
        facts.append(None)
        self.assertNotIn(None,r.derive_for_concept('concept:basketball'))

    def test_composite_identity(self):
        r = SemanticResolver(build_genesis_registry())
        x = r.compose('one','a','b')
        self.assertIs(x,r.compose('one','b','a'))
        self.assertTrue(r.compose('one','a','b',ordered=True).ordered)
        self.assertEqual(r.compose('two','a','b').uid,'two')

    def test_binding(self):
        for ids in [('a','b'),('b','a')]:
            w = MultiDomainKnowledgeEngine()
            w.register_principle(principle('p','z','x','has'))
            for i in ids:
                w.add_entity(i,{'x':ExactQty(Fraction(1 if i=='a' else 2),'m')})
                w.add_relation('item','has',i)
                w.add_relation('item','has',i)
            self.assertEqual(w.query_related_agg('item','has','x','sum')['value'],'3')
            with TemporaryDirectory() as d:
                w.save_package(d+'/w.json')
                other = w.load_package(d+'/w.json')
            for obj in (w,other):
                answer = obj.query('item','z')
                self.assertEqual(answer.status,'unknown')
                self.assertIn('ambiguous',answer.missing[0])

    def test_agreement(self):
        w = self.engine
        for pid in ('a','b'):
            w.register_principle(principle(pid,'z','x'))
        self.assertEqual(w.query('item','z').principles_examined,2)
        w.register_principle(principle('b','z','y'))
        self.assertEqual(w.query('item','z').status,'contradicted')
        self.assertEqual(w.query('item','z',detect_contradictions=False).status,'derived')

    def test_output_change(self):
        w = self.engine
        w.register_principle(principle('p','z','x'))
        w.register_principle(principle('p','other','y'))
        self.assertEqual(w.query('item','z').status,'unknown')
        self.assertEqual(w.query('item','other').value.value,2)

    def test_strict_dependencies(self):
        w = self.engine
        w.register_principle(principle('a','mid','x'))
        w.register_principle(principle('b','z','mid'))
        w.register_principle(principle('c','z','y',cost=2))
        self.assertEqual(w.query('item','z').value.value,1)
        self.assertTrue(w.query_strict_contradictions('item','z')['contradicted'])

    def test_independent_halting(self):
        tree = build_genesis_registry().primitives
        model = UnifiedQuarkConceptModel(tree,{p.uid:i for i,p in enumerate(tree.all_primitives())},
            1,[TypedEdge(0,1,RelationType.CAUSES)],num_nodes=2,dim=4,max_hops=3,halt_threshold=.1).eval()
        with torch.no_grad():
            model.graph.query_proj.weight.zero_()
            for op in model.graph.rel_ops:
                op.weight.copy_(torch.eye(4))
            states = torch.zeros(2,2,4)
            states[:,0,:] = torch.tensor([[.4],[1.]])
            ids = torch.zeros(2,dtype=torch.long)
            single = torch.cat([model.forward_propagate(x[None],ids[:1])[0] for x in states])
            batch = model.forward_propagate(states,ids)[0]
            torch.testing.assert_close(batch,single)

    def test_cascade(self):
        from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary
        lib = CognitiveTokenLibrary()
        for tid,deps in [('a',('p','p','c')),('b',('p',)),('c',('a','b')),('d',('q',))]:
            lib.register(CognitiveToken(tid,E('CONST',(1,)),(),dependencies=deps))
        self.assertEqual(lib.invalidate_dependency('p'),['a','b','c'])
        self.assertEqual(list(lib.tokens),['d'])

    def test_promotion_after_deletion(self):
        from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary
        from concept.tokens.compositional_solver import promote_fortified
        lib = CognitiveTokenLibrary()
        for i in range(2):
            lib.register(CognitiveToken(f'tok:p_{i}',E('PRIM',('rot90',)),(),dependencies=(str(i),)))
        old = lib.tokens['tok:p_1']
        lib.invalidate_dependency('0')
        cases = [E('APPLY',(E('PRIM',('rot90',)),E('SELECT_COLOR',(i,)))) for i in (1,2,3)]
        result = promote_fortified(cases,lib,prefix='tok:p')
        self.assertEqual(len(result.promoted),1)
        self.assertIs(lib.tokens['tok:p_1'],old)

    def test_replacing_macro_detaches_old_parents(self):
        from concept.architecture.indexed_engine import IndexedRuleEngine, PersistentRule
        engine = IndexedRuleEngine()
        for name,src,dst in [('one','a','b'),('two','b','c')]:
            engine.add_rule(PersistentRule(name,name,frozenset([src]),consequence=dst))
        engine.consolidate_two_step_macro('one','two','m')
        engine.add_rule(PersistentRule('m','replacement',frozenset(['p']),consequence='q'))
        engine.remove_rule('one')
        self.assertIn('m',engine.rules)

    def test_indexed_empty_premise(self):
        from concept.architecture.indexed_engine import IndexedRuleEngine, PersistentRule
        engine = IndexedRuleEngine()
        engine.add_rule(PersistentRule('a','seed',frozenset(),consequence='start'))
        engine.add_rule(PersistentRule('b','step',frozenset(['start']),consequence='goal'))
        self.assertEqual(engine.query_full_scan([], 'goal').status,'true')
        self.assertEqual(engine.query_indexed([], 'goal').status,'true')
        engine.remove_rule('a')
        self.assertEqual(engine.query_indexed([], 'goal').status,'unknown')

    def test_missing_evidence_cannot_credit_a_solution(self):
        from concept.tokens.autonomous_reasoner import AutonomousReasoner
        demos = [({'x':Fraction(x)},Fraction(2*x)) for x in range(1,5)]
        for promote in (True,False):
            reasoner = AutonomousReasoner(guide=True)
            with self.assertRaisesRegex(ValueError,'missing_evidence'):
                reasoner.experience('empty',demos,[],('x',),promote=promote)
            self.assertFalse(reasoner.validated)
            self.assertFalse(reasoner.graph.sources)
