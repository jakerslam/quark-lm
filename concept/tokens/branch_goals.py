"""Bounded exact complement lookup and lifting of verified sibling calls."""
from collections import defaultdict
from fractions import Fraction

from concept.tokens.anti_unify import ExprNode as E, ParamVar
from concept.tokens.constructive_reasoner import NUMBER, inverse


def find_pair(solver, demos, names, work, excluded=frozenset()):
    """Search unary branches with a shared work budget, independent of acquisition order."""
    envs = [env for env, _ in demos]
    target = tuple(Fraction(y) for _, y in demos)
    if not demos:
        return None
    def allowed(tid, stack=()):
        if tid in stack or solver.domains.get(tid) != "number":
            return False
        tok = solver.lib.tokens[tid]
        return (tid not in excluded and tok.epistemic_status == "validated"
                and all(allowed(d, stack+(tid,)) for d in tok.dependencies if d.startswith("tok:")))

    bank = {}
    solver._memo = {} if solver.memoize_calls else None
    for tid in sorted(solver.lib.tokens):
        token = solver.lib.tokens[tid]
        if len(token.param_names) != 1 or not allowed(tid):
            continue
        if any(t != "number" for _, t in token.template.variables_typed()):
            continue
        work.retrieved += 1
        work.retrieved_ids.append(tid)
        for name in names:
            work.charge()
            branch = E("CALL", (tid, E("VAR", (name,))))
            values = solver._eval_expr(branch, envs, "number", work)
            if values is None:
                continue
            if values == target:
                return branch
            bank.setdefault(values, branch)
            for op in NUMBER:
                for side in ((0,) if op in ("ADD", "MUL") else (0, 1)):
                    work.inverse(len(demos))
                    wanted = inverse(op, target, values, side, "number")
                    if not wanted or wanted[0] not in bank:
                        continue
                    other = bank[wanted[0]]
                    work.charge()
                    expr = E(op, (other, branch) if side else (branch, other))
                    if solver._eval_expr(expr, envs, "number", work) == target:
                        work.event(kind="branch_join", expression=expr.pretty())
                        return expr
    return None


def lift_pairs(graph):
    """Group actual verified binary combinations by operator and shared input."""
    groups = defaultdict(list)
    x = ParamVar("x", "number")
    for sid, source in graph.sources.items():
        body = source.original
        if source.domain != "number" or not isinstance(body, E) or body.op not in NUMBER:
            continue
        if not all(isinstance(a, E) and a.op == "CALL" and a.args[1:] == (x,) for a in body.args):
            continue
        groups[body.op].append((sid, body, source.validation))
    for group in groups.values():
        programs = [body for _,body,_ in group]
        columns = list(zip(*(tuple(a.args[0] for a in body.args) for body in programs)))
        varying = list(dict.fromkeys(col for col in columns if len(set(col)) > 1))
        if not varying:
            continue
        checks = [(tuple(col[i] for col in varying), env["x"], y)
                  for i,(_,_,rows) in enumerate(group) for env,y in rows]
        tid = graph.learn_operations(programs, checks)
        if tid:
            graph.events.append(dict(kind="operation_support", token=tid,
                                     sources=[sid for sid,_,_ in group]))
            yield tid
