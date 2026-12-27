import unittest
from unittest.mock import Mock

from concept.tokens.anti_unify import ExprNode as E, ParamVar
from concept.tokens.constructive_reasoner import Constructor
from concept.tokens.structural_matching import align


class SearchReviewTests(unittest.TestCase):
    def test_failed_match_can_retry_with_same_bindings(self):
        bindings = {"existing": 7}
        k = ParamVar("k", "number")
        template = E("ADD", (k, k))
        def attempt(pair):
            return align(template, E("ADD", pair), parameters={"k"},
                         bindings=bindings)["compatible"]
        self.assertFalse(attempt((2, 3)))
        self.assertEqual(bindings, {"existing": 7})
        self.assertTrue(attempt((3, 3)))
        self.assertEqual(bindings["k"], 3)

    def test_literal_correspondence_includes_unchanged_positions(self):
        for pair in ((2, 3), (3, 2)):
            result = align(E("ADD", (2, 2)), E("ADD", pair), literal_parameters=True)
            self.assertFalse(result["compatible"])

    def test_recent_slot_stops_after_first_eligible_token(self):
        lib, index = Mock(), Mock()
        lib.tokens = dict.fromkeys(range(1000))
        index.retrieve.return_value = ([], {"visited": 0})
        solver = Constructor(lib, dict.fromkeys(lib.tokens, "number"),
                             index=index, recent_reserve=1)
        solver.blocked = Mock(side_effect=[True, False])
        _, work = solver.solve([({"x": 1}, 1)], ("x",))
        self.assertEqual(work.retrieved_ids, [998])
        self.assertEqual(solver.blocked.call_count, 2)

    def test_exact_complement_recombines_two_branches(self):
        from fractions import Fraction
        from concept.tokens.unified_scheduler import UnifiedScheduler
        from concept.tokens.constructive_reasoner import Work
        from concept.quantitative.engine import eval_math_expr
        demos = [({"x": x, "y": y}, Fraction((x+2)*(y+3)))
                 for x,y in ((1,2),(3,5),(6,4),(7,8),(9,2))]
        work = Work(400, 100000)
        expr, metrics = UnifiedScheduler(residual_join=True).solve(
            demos, ("x", "y"), "number", work)
        self.assertEqual(eval_math_expr(expr, {"x": 11, "y": 13}), 208)
        self.assertEqual(metrics.trace[-1]["kind"], "residual_join")
        self.assertGreater(work.inverse_ops, 0)
