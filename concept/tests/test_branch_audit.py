import unittest
from fractions import Fraction
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.constructive_reasoner import ConsolidatingLearner
from concept.benchmarks.branch_audit import run


class BranchAudit(unittest.TestCase):
    def test_alpha_and_restore(self):
        def add(learner, name, value):
            return learner.promote(name, E("ADD", (E("VAR", (name,)), value)),
                                   (name,), [({name: 5}, 7)])
        a = ConsolidatingLearner(incremental=True)
        b = ConsolidatingLearner(incremental=True)
        tid = add(a, "x", 2)
        self.assertTrue(tid)
        self.assertEqual(tid, add(b, "y", Fraction(2)))
        restored = ConsolidatingLearner.restore(a.serialize())
        self.assertTrue(restored.incremental)
        self.assertIsNone(add(restored, "z", 2))
        self.assertEqual(len(restored.graph.lib.tokens), 1)
        self.assertEqual(restored.graph.execute("z", {"z": 9}), 11)

    def test_order_and_free_variable(self):
        learner = ConsolidatingLearner(incremental=True)
        x,y = E("VAR",("x",)), E("VAR",("y",))
        expr = E("SUB",(x,y))
        held = [({"x":7,"y":3},4)]
        first = learner.promote("a",expr,("x","y"),held)
        second = learner.promote("b",expr,("y","x"),held)
        self.assertTrue(first and second)
        self.assertNotEqual(first,second)
        with self.assertRaises(ValueError):
            learner.promote("bad",expr,("x",),held)

    def test_branch_reuse(self):
        data = run(True)
        for row in data["results"]:
            if row["mode"] == "pair":
                self.assertTrue(row["correct"])
                self.assertEqual(set(row["calls"]), {data["ids"][i] for i in row["pair"]})
            if row["mode"].startswith("without"):
                self.assertFalse(row["correct"])
        self.assertTrue(all(c["correct"] for c in data["checks"]))
