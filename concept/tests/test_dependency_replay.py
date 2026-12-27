import unittest

from concept.quantitative.engine import eval_math_expr, MathError
from concept.tokens.anti_unify import ExprNode as E, ParamVar
from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary
from concept.benchmarks.dependency_replay import Cache


class MemoTests(unittest.TestCase):
    def setUp(self):
        self.lib = CognitiveTokenLibrary()
        body = E("ADD", (ParamVar("p", "number"), E("VAR", ("offset",))))
        self.lib.register(CognitiveToken("tok:test", body, ("p",), "fixture"))
        self.call = E("CALL", ("tok:test", 2))
        self.cache = Cache()

    def evaluate(self, offset, **options):
        return eval_math_expr(self.call, {"offset": offset}, self.lib, _memo=self.cache, **options)

    def test_scoped_values_and_depth(self):
        self.assertEqual(self.evaluate(3), 5)
        self.assertEqual(self.evaluate(3), 5)
        self.assertEqual(self.cache.hits, 1)
        self.assertEqual(self.evaluate(4), 6)
        self.assertIsInstance(self.evaluate(3, _max_depth=1), MathError)
        self.assertIsInstance(self.evaluate(True), MathError)
        self.assertEqual(len(self.cache), 2)

    def test_full_trace_bypasses_cache(self):
        self.evaluate(3)
        ops = []
        self.assertEqual(self.evaluate(3, _trace=[], _on_op=lambda op,d: ops.append(op)), 5)
        self.assertEqual(ops, ["CALL", "ADD"])
        self.assertEqual(self.cache.hits, 0)
