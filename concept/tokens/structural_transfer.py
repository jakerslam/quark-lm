"""Constrained analogies over typed expressions and supplied domain contracts."""
from dataclasses import dataclass
from itertools import permutations

from concept.tokens.anti_unify import ExprNode as E, ParamVar as P
from concept.tokens.structural_matching import align
from concept.quantitative.engine import eval_math_expr, MathError
from concept.tokens.recursive_library import substitute


@dataclass(frozen=True)
class Role:
    name: str
    kind: str
    dimension: tuple


def dimension(expr, roles):
    if isinstance(expr, P): return roles[expr.name].dimension
    if not isinstance(expr, E): return ()
    if expr.op not in ("ADD","SUB","MUL","DIV"): raise ValueError("unsupported_relation")
    a,b = (dimension(v,roles) for v in expr.args)
    width = max(len(a),len(b))
    a,b = a+(0,)*(width-len(a)), b+(0,)*(width-len(b))
    if expr.op in ("ADD","SUB"):
        if a != b: raise ValueError("incompatible_dimensions")
        return a
    sign = 1 if expr.op == "MUL" else -1
    return tuple(x+sign*y for x,y in zip(a,b))


def transfer(token_id, graph, source_roles, target_roles, target_relation, output_dimension, observations):
    """Propose a role-preserving mapping, check dimensions and verify independent observations.

    The target relation and role kinds are supplied by the domain adapter. This
    function does not infer physical meaning from numerical similarity.
    """
    token = graph.lib.tokens[token_id]
    if graph.domains[token_id] != "number" or len(token.param_names) != len(source_roles):
        return {"status":"incompatible_signature"}
    if not observations: return {"status":"insufficient_evidence"}
    source_roles = {r.name:r for r in source_roles}
    targets = {r.name:r for r in target_roles}
    source = graph.expand(token.template)
    try:
        source_dimension = dimension(source, source_roles)
        if dimension(target_relation, targets) != tuple(output_dimension):
            return {"status":"incompatible_dimensions"}
    except (KeyError,ValueError):
        return {"status":"incompatible_dimensions"}
    for names in permutations(targets):
        mapping = dict(zip(token.param_names,names))
        if any(source_roles[a].kind != targets[b].kind for a,b in mapping.items()): continue
        match = align(source,target_relation,roles=mapping)
        if not match["compatible"]: continue
        expr = E("CALL",(token_id,*(E("VAR",(mapping[p],)) for p in token.param_names)))
        values = [eval_math_expr(expr,env,graph.lib,_max_depth=64) for env,_ in observations]
        if all(not isinstance(v,MathError) and v == y for v,(_,y) in zip(values,observations)):
            return {"status":"verified","mapping":mapping,"expression":expr,"alignment":match,
                    "semantic_roles":"supplied","source_dimension":source_dimension,"dimension":tuple(output_dimension)}
    return {"status":"no_verified_correspondence"}
