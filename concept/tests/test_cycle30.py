import json
import unittest
from fractions import Fraction as F

from concept.tokens.anti_unify import ExprNode as E, ParamVar as P
from concept.tokens.structural_matching import align
from concept.tokens.constructive_reasoner import Constructor, ConsolidatingLearner, inverse
from concept.tokens.canonical_storage import split, join, sizes
from concept.tokens.recursive_library import RecursiveLibrary
from concept.tokens.structural_transfer import Role, transfer
from concept.tokens.constructive_inspector import inspect_search
from concept.benchmarks.cycle30_tasks import workloads, confirmation


class ConstructiveTests(unittest.TestCase):
    def test_inverse_order_and_undefined(self):
        self.assertEqual(inverse("SUB",(F(3),),(F(8),),0,"number"), ((F(5),),))
        self.assertEqual(inverse("SUB",(F(3),),(F(8),),1,"number"), ((F(11),),))
        self.assertEqual(inverse("DIV",(F(4),),(F(8),),0,"number"), ((F(2),),))
        self.assertFalse(inverse("MUL",(F(4),),(F(0),),0,"number"))

    def test_shared_matching_preserves_types_and_repetition(self):
        a=E("MUL",(P("x","number"),P("x","number")))
        self.assertTrue(align(a,E("MUL",(P("y","number"),P("y","number"))))["compatible"])
        self.assertFalse(align(a,E("MUL",(P("y","number"),P("z","number"))))["compatible"])
        self.assertFalse(align(P("x","number"),P("x","bool"))["compatible"])
        p=E("ADD",(P("k","number"),P("k","number")))
        self.assertFalse(align(p,E("ADD",(2,3)),parameters={"k"})["compatible"])

    def test_numeric_learning_storage_and_inspection(self):
        learner=ConsolidatingLearner()
        d=[({"x":F(x)},F(2*x+3)) for x in (-3,-1,0,2,5)]
        h=[({"x":F(x)},F(2*x+3)) for x in (11,13)]
        expr,work=learner.solve(d,("x",))
        self.assertIsNotNone(expr)
        token=learner.promote("first",expr,("x",),h)
        self.assertIsNotNone(token)
        graph=learner.graph
        a,b=split(graph)
        restored=RecursiveLibrary.restore(json.dumps(join(a,b)))
        self.assertEqual(restored.execute("first",{"x":7}),17)
        self.assertTrue(sizes(graph)["round_trip"])
        restored_learner=ConsolidatingLearner.restore(learner.serialize())
        self.assertEqual(restored_learner.graph.execute("first",{"x":7}),17)
        self.assertEqual(restored_learner.costs,learner.costs)
        b["active_sha256"]="bad"
        with self.assertRaises(ValueError): join(a,b)
        inspected=inspect_search(graph,d,("x",))
        self.assertEqual(inspected["kind"],"recorded_search")
        self.assertIsNotNone(inspected["execution"])

    def test_equivalent_programs_share_implementation(self):
        learner=ConsolidatingLearner()
        held=[({"x":F(x)},F(x+2)) for x in (1,4,7)]
        x=E("VAR",("x",))
        first=E("ADD",(x,2))
        second=E("SUB",(x,-2))
        token=learner.promote("one",first,("x",),held)
        self.assertIsNotNone(token)
        self.assertIsNone(learner.promote("two",second,("x",),held))
        self.assertEqual(learner.graph.execute("two",{"x":8}),10)
        self.assertEqual(learner.events[-1]["kind"],"reused")

    def test_boolean_learning_without_supplied_program(self):
        p,q,r=(E("VAR",(n,)) for n in "pqr")
        from concept.benchmarks.cycle30_tasks import Task
        task=Task("logic",E("AND",(E("OR",(p,q)),E("NOT",(r,)))),tuple("pqr"),"logic")
        d,h=task.samples(3003)
        learner=ConsolidatingLearner()
        expr,_=learner.solve(d,task.names,"logic")
        self.assertIsNotNone(expr)
        token=learner.promote(task.name,expr,task.names,h,"logic")
        self.assertIsNotNone(token)
        self.assertEqual(learner.graph.execute(task.name,{"p":True,"q":False,"r":False}),True)

    def test_transfer_rejects_wrong_dimensions_and_evidence(self):
        from concept.benchmarks.cycle30_diagnostics import grounded
        g=grounded()
        self.assertEqual(g["verified_transfer"]["status"],"verified")
        self.assertEqual(g["wrong_dimensions"]["status"],"incompatible_dimensions")
        self.assertEqual(g["wrong_roles"]["status"],"no_verified_correspondence")
        self.assertEqual(g["wrong_evidence"]["status"],"no_verified_correspondence")

    def test_family_inference_is_activated(self):
        from concept.benchmarks.cycle30_campaign import initial_states
        states,_=initial_states(3001)
        learner=states["D_analogy"]
        demos=[({"x":F(x)},F(x+17)) for x in (-3,-1,0,2,5)]
        expr,work=learner.solve(demos,("x",))
        from concept.quantitative.engine import eval_math_expr
        self.assertGreater(work.inferred_bindings,0)
        self.assertEqual(eval_math_expr(expr,{"x":11},learner.graph.lib),28)

    def test_partitions_and_budgets(self):
        for task in workloads()[2]+confirmation()[0]:
            d,h=task.samples(3001)
            self.assertFalse(set(tuple(sorted(e.items())) for e,_ in d) &
                             set(tuple(sorted(e.items())) for e,_ in h))
            expr,w=Constructor().solve(d,task.names)
            self.assertLessEqual(w.constructed,w.limit)
            self.assertLessEqual(w.primitives,w.primitive_limit)


if __name__ == "__main__": unittest.main()
