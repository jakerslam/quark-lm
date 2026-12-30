"""Run the original Cycle 85 panel with conventional controls and alternating arm order."""

import ast
import inspect
import json
from pathlib import Path

from concept.benchmarks import autoresearch_cycle85 as original
from concept.benchmarks import cycle86_reference as reference

r = reference.rel


def conventional(premise, goal, *, max_states, reserved_native, max_steps, **kwargs):
    """Goal-conditioned projection and association, with a bounded native retry."""
    direct, _ = r.derive_with_strategy_seq(premise, goal, (), max_steps=max_steps)
    calls = 1
    proof = direct
    projected = [(premise, ())]
    while proof is None and projected and calls < max_states - reserved_native:
        state, ops = projected.pop()
        if state.args[1].op == "INTER":
            for op in ("inter_proj_r", "inter_proj_l"):
                nxt, _ = r.apply_strategy_seq(state, (op,))
                projected.append((nxt, ops + (op,)))
            continue
        # Orient toward whichever boundary of the demanded composition is exposed.
        right = goal.args[1]
        direction = (
            "reassoc_right"
            if right.op == "COMP" and right.args[1].op == "TOP"
            else "reassoc_left"
        )
        proof, _ = r.derive_with_strategy_seq(
            premise, goal, ops + (direction,), max_steps=max_steps
        )
        calls += 1
    fallback = proof is None and calls < max_states
    if fallback:
        answer = r.discover_strategy_guided(
            premise,
            goal,
            guidance_mode="native",
            max_states=max_states - calls,
            max_steps=max_steps,
        )
        proof = answer["steps"]
        calls += answer["proof_attempts"]
    return dict(
        found=bool(proof),
        steps=proof,
        proof_attempts=calls,
        states_popped=calls,
        fallback_used=fallback,
    )


def panel():
    # Extract the unchanged original workload construction up through the arm
    # declaration. This avoids copying or writing the historical artifact.
    tree = ast.parse(inspect.getsource(original.main))
    function = tree.body[0]
    function.body = [
        node
        for node in function.body
        if not isinstance(node, ast.AnnAssign) or node.value is not None
    ]
    function.body = function.body[
        : next(
            i
            for i, node in enumerate(function.body)
            if isinstance(node, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == "arms" for t in node.targets)
        )
    ]
    function.body.extend(
        ast.parse(
            "return eval_families, patterns, train_cpu_ms+ind_cpu_ms, train_obs, train_cpu_ms"
        ).body
    )
    namespace = dict(vars(original))
    exec(compile(ast.fix_missing_locations(tree), original.__file__, "exec"), namespace)
    return namespace["main"]()


def run():
    data = []
    for rep in range(3):
        cases, patterns, setup, observations, collection = panel()
        import time

        start = time.process_time()
        labels = {}
        for _, state, goal, success in observations:
            feature = tuple(
                r._truncate_rel_expr(r._normalize_single_rel_var(expr), 3)
                for expr in (state, goal)
            )
            labels.setdefault(feature, set()).add(success)
        classifier = [
            feature for feature, outcomes in labels.items() if outcomes == {True}
        ]
        classifier_setup = collection + 1000 * (time.process_time() - start)
        methods = [
            "native",
            "soft_protected",
            "interleaved",
            "conventional",
            "classifier",
        ]
        for mode in methods[:: (-1) ** rep]:
            rows = []
            for family, problems in cases.items():
                for p, g, want in problems:
                    fn = (
                        conventional
                        if mode == "conventional"
                        else r.discover_strategy_guided
                    )
                    answer, cpu, wall = original._measure(
                        lambda: fn(
                            p,
                            g,
                            max_states=40,
                            reserved_native=8,
                            max_steps=64,
                            guidance_mode=(
                                "soft_protected" if mode == "classifier" else mode
                            ),
                            verification_patterns=(
                                classifier if mode == "classifier" else patterns
                            ),
                        )
                    )
                    if answer["found"]:
                        assert r.verify_proof(p, g, answer["steps"])[0]
                    rows.append(
                        [
                            family,
                            want,
                            answer["found"],
                            answer["proof_attempts"],
                            cpu,
                            wall,
                        ]
                    )
            data.append(
                dict(
                    rep=rep,
                    method=mode,
                    train_ms=(
                        classifier_setup
                        if mode == "classifier"
                        else setup if mode in ("soft_protected", "interleaved") else 0
                    ),
                    rows=rows,
                )
            )
    Path("docs/cycle86/guidance.json").write_text(json.dumps(data))


if __name__ == "__main__":
    run()
