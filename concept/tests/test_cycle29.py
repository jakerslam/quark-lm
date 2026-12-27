import json
import unittest
from fractions import Fraction

from concept.benchmarks.cycle29_diagnostics import domains, warm_reasoner, operation_parameters
from concept.quantitative.engine import MathError, eval_math_expr
from concept.quantitative.lazy_search import Budget, goal_directed_search
from concept.tokens.anti_unify import ExprNode as E, ParamVar as P
from concept.tokens.autonomous_reasoner import AutonomousReasoner
from concept.tokens.cognitive_inspector import CognitiveInspector, separating_query, verify_query
from concept.tokens.recursive_library import RecursiveLibrary, references


class Cycle29Tests(unittest.TestCase):
    def test_recursive_learning_restore_and_reversal(self):
        learner = warm_reasoner()
        graph = learner.graph
        self.assertGreaterEqual(max(graph.lib.dependency_depth(t) for t in graph.lib.tokens), 2)
        restored = RecursiveLibrary.restore(graph.serialized())
        for sid, source in restored.sources.items():
            env = {"x": Fraction(-5, 2), "y": 3}
            from concept.tokens.recursive_library import run_expression
            self.assertEqual(restored.execute(sid, env), run_expression(source.original, env, restored.lib))
        while restored.undo():
            pass
        self.assertFalse(restored.lib.tokens)

    def test_invalid_evidence_and_cycle_rejected(self):
        graph = warm_reasoner().graph
        with self.assertRaises(ValueError):
            graph.add_source("bad", E("ADD", (P("x", "number"), 1)), "number", "bad", [({"x": 2}, 9)])
        tid = next(iter(graph.lib.tokens))
        token = graph.lib.tokens[tid]
        token.template = E("CALL", (tid, *(P(p, "number") for p in token.param_names)))
        token.dependencies = (tid,)
        with self.assertRaises(ValueError):
            RecursiveLibrary.restore(graph.serialized())

    def test_inspection_and_counterfactual(self):
        graph = warm_reasoner().graph
        sid = next(s for s, source in graph.sources.items() if references(source.body))
        inspector = CognitiveInspector(graph)
        source = graph.sources[sid]
        result = inspector.execute(source.body, {"x": 2}, "full")
        self.assertTrue(result["tree"])
        self.assertEqual(result["result"], graph.execute(sid, {"x": 2}))
        self.assertEqual(inspector.counterfactual(source.body, {"x": 3})["kind"], "counterfactual_replay")
        self.assertTrue(inspector.provenance(sid)["evidence"])

    def test_learner_state_roundtrip(self):
        learner = warm_reasoner()
        learner.guide = True
        train, held = [({"x": 0}, 0), ({"x": 1}, 1)], [({"x": -2}, 4)]
        learner.experience("ambiguous", train, held, ("x",))
        restored = AutonomousReasoner.from_json(learner.save())
        self.assertEqual(restored.rejected, learner.rejected)
        self.assertEqual(restored.graph.serialized(), learner.graph.serialized())
        self.assertTrue(restored.experience("ambiguous", train, held, ("x",))["correct"])

    def test_goal_search_and_scoped_failure(self):
        x, y = E("VAR", ("x",)), E("VAR", ("y",))
        demos = [({"x": a, "y": b}, (a + 2) * b) for a, b in ((2, 3), (4, 7), (8, 2))]
        b = Budget(candidates=1200, primitives=100000)
        expr = goal_directed_search(demos, ("x", "y"), None, [], b)
        self.assertIsNotNone(expr)
        self.assertEqual(eval_math_expr(expr, {"x": -3, "y": 5}), -5)
        learner = AutonomousReasoner(guide=True)
        train, held = [({"x": 0}, 0), ({"x": 1}, 1)], [({"x": -2}, 4)]
        self.assertFalse(learner.experience("a", train, held, ("x",))["correct"])
        self.assertTrue(learner.experience("a", train, held, ("x",))["correct"])
        self.assertLessEqual(b.constructed, b.candidates)

    def test_domain_factors_and_external_evidence(self):
        result = domains()
        self.assertTrue(result["invalid_rejected"])
        for domain in ("logic", "spatial"):
            self.assertTrue(result["domains"][domain]["tokens"])
        x = E("VAR", ("x",))
        proposal = separating_query([x, E("MUL", (x, x))], [{"x": 0}, {"x": 2}], None)
        self.assertEqual(proposal["status"], "needs_external_evidence")
        self.assertEqual(verify_query(proposal, lambda e: e["x"] ** 2)["compatible_candidates"], [1])

    def test_learned_operation_parameters(self):
        result = operation_parameters(warm_reasoner().graph)
        self.assertTrue(result["correct"])
        self.assertTrue(result["restored"])


if __name__ == "__main__":
    unittest.main()
