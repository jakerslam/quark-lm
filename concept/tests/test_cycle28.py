import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path

from concept.benchmarks.cycle28_families import acquire_families, composition_experiment
from concept.benchmarks.cycle28_novelty import equivalent
from concept.quantitative.engine import MathError, eval_math_expr
from concept.quantitative.lazy_search import Budget, search, shallow_composition_search
from concept.quantitative.selective_synth import eval_math_instrumented, consolidate_library
from concept.quantitative.bottom_up_synth import validate_and_register_token
from concept.tokens.abstraction import infer, FamilyIndex
from concept.tokens.anti_unify import ExprNode as E, ParamVar as P
from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary


class Cycle28Tests(unittest.TestCase):
    def test_family_roundtrip_and_inference(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "families.json"
            index, report = acquire_families(path)
            self.assertEqual(len(index.families), 3)
            self.assertTrue(all(row["correct"] for row in report["unseen"]))
            restored = FamilyIndex.load(path)
            self.assertEqual(set(restored.families), set(index.families))
            self.assertTrue(composition_experiment(restored)["correct"])
            affine = next(f for f in restored.families.values() if len(f.parameters) == 2)
            tpl = restored.lib.tokens[affine.token_id].template
            self.assertEqual(infer(tpl, affine.inputs, affine.parameters, [({"x": 3}, 10)], restored.lib)[0],
                             "underdetermined")
            self.assertEqual(infer(tpl, affine.inputs, affine.parameters,
                                   [({"x": 3}, 10), ({"x": 3}, 11)], restored.lib)[0], "inconsistent")

    def test_evaluator_parity_and_scoping(self):
        lib = CognitiveTokenLibrary()
        lib.register(CognitiveToken("tok:inner", E("ADD", (P("v"), 2)), ("v",)))
        lib.register(CognitiveToken("tok:outer", E("CALL", ("tok:inner", P("x"))), ("x",)))
        expressions = [E("CALL", ("tok:outer", F(1, 2))), E("DIV", (1, 0)),
                       E("IF_GT", (2, 1, 7, E("DIV", (1, 0)))), E("CALL", ("tok:missing",)),
                       E("ADD", (1,)), E("CALL", ("tok:inner", "bad"))]
        for expr in expressions:
            stats = {}
            self.assertEqual(eval_math_expr(expr, {}, lib), eval_math_instrumented(expr, {}, lib, stats=stats))
        stats = {}
        self.assertEqual(eval_math_instrumented(expressions[0], {}, lib, stats=stats), F(5, 2))
        self.assertEqual(stats["call_execs"], 2)
        self.assertEqual(stats["recursive_call_execs"], 1)
        self.assertEqual(eval_math_expr(expressions[1], {}, lib), MathError("division_by_zero"))

    def test_budget_and_validation(self):
        lib = CognitiveTokenLibrary()
        self.assertEqual(validate_and_register_token(lib, "tok:bad", E("ADD", (P("z"), 1)),
                                                     ("x",), [({"x": 2}, 3)], strict=True), "invalid_signature")
        self.assertEqual(validate_and_register_token(lib, "tok:empty", E("ADD", (P("x"), 1)),
                                                     ("x",), [], strict=True), "validation_missing")
        b = Budget(candidates=5, primitives=4)
        search([({"x": 2}, 99), ({"x": 5}, 199)], ("x",), lib, [], b)
        self.assertLessEqual(b.constructed, 5)
        self.assertLessEqual(b.primitive_execs, 4)
        self.assertEqual(b.constructed, b.evaluated)

    def test_consolidation_preserves_external_ids_and_novelty(self):
        lib = CognitiveTokenLibrary()
        for tid in ("tok:a", "tok:b"):
            lib.register(CognitiveToken(tid, E("ADD", (P("x", "number"), 1)), ("x",), "same"))
        merged, report = consolidate_library(lib)
        self.assertEqual(len(report.removed_duplicates), 1)
        for tid in lib.tokens:
            self.assertEqual(eval_math_expr(E("CALL", (tid, 5)), {}, merged), 6)
        x = E("VAR", ("x",))
        self.assertTrue(equivalent(E("ADD", (x, x)), E("MUL", (2, x))))
        self.assertFalse(equivalent(E("ADD", (x, 1)), E("MUL", (2, x))))

    def test_consolidation_respects_full_signature(self):
        lib = CognitiveTokenLibrary()
        lib.register(CognitiveToken("tok:a", E("ADD", (P("x", "number"), 1)), ("x",), "same"))
        lib.register(CognitiveToken("tok:b", E("ADD", (P("x", "number"), 1)), ("x", "unused"), "same"))
        lib.register(CognitiveToken("tok:c", E("ADD", (P("x", "int"), 1)), ("x",), "same"))
        merged, report = consolidate_library(lib)
        self.assertEqual(report.canonical_count, 3)
        self.assertEqual(eval_math_expr(E("CALL", ("tok:b", 4, 9)), {}, merged), 5)

    def test_shallow_search_reuses_validated_callable(self):
        lib = CognitiveTokenLibrary()
        status = validate_and_register_token(lib, "tok:shift", E("ADD", (P("x", "number"), 17)),
                                             ("x",), [({"x": 4}, 21)], strict=True)
        self.assertEqual(status, "promoted_validated")
        demos = [({"x": x, "y": y}, (x + 17) * y) for x, y in ((2, 3), (5, 7), (8, 4))]
        b = Budget(candidates=200, primitives=10000)
        expr = shallow_composition_search(demos, ("x", "y"), lib, ["tok:shift"], b)
        trace = []
        self.assertIsNotNone(expr)
        self.assertEqual(eval_math_expr(expr, {"x": -3, "y": 2}, lib, _trace=trace), 28)
        self.assertTrue(any(op == "CALL" and value.startswith("tok:shift(") for op, value in trace))
        self.assertLessEqual(b.constructed, 200)

    def test_unverified_callable_cannot_be_promoted_or_invoked(self):
        lib = CognitiveTokenLibrary()
        lib.register(CognitiveToken("tok:unknown", E("ADD", (P("x", "number"), 1)), ("x",)))
        self.assertEqual(validate_and_register_token(lib, "tok:wrapper", E("CALL", ("tok:unknown", P("x"))),
                                                    ("x",), [({"x": 2}, 3)], strict=True), "invalid_signature")
        self.assertEqual(eval_math_expr(E("INVOKE", ("tok:unknown", 2)), {}, lib), MathError("invalid_callable"))


if __name__ == "__main__":
    unittest.main()
