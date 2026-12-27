"""Shared typed structural correspondence for recognition and abstraction."""
from fractions import Fraction

from concept.tokens.anti_unify import ExprNode as E, ParamVar as P


def align(left, right, *, operators=None, roles=None, literal_parameters=False,
          parameters=frozenset(), bindings=None, rename=True):
    """Match ordered structure, preserving repeated variables and explicit role constraints.

    Named parameters may bind numeric literals. Other variables correspond
    bijectively when renaming is enabled. Operator correspondence is supplied.
    """
    operators, roles = operators or {}, roles or {}
    destination = bindings
    bindings = dict(bindings or {})
    seen_literals = {}
    mapping, reverse, literals, differences = {}, {}, {}, []
    def walk(a,b):
        if isinstance(a,P) and a.name in parameters:
            if type(b) not in (int,Fraction): return False
            if a.param_type not in ("number","any"): return False
            if a.name in bindings: return bindings[a.name] == b
            bindings[a.name] = Fraction(b)
            return True
        if isinstance(a,P) and isinstance(b,P):
            if a.param_type != b.param_type: return False
            if not rename: return a == b
            if a.name in roles and roles[a.name] != b.name: return False
            if a.name in mapping: return mapping[a.name] == b.name
            if b.name in reverse: return False
            mapping[a.name], reverse[b.name] = b.name, a.name
            return True
        if isinstance(a,E) and isinstance(b,E):
            if operators.get(a.op,a.op) != b.op or len(a.args) != len(b.args):
                differences.append([a.op,b.op])
                return False
            return all(walk(x,y) for x,y in zip(a.args,b.args))
        if literal_parameters and type(a) in (int,Fraction) and type(b) in (int,Fraction):
            if a in seen_literals and seen_literals[a] != b: return False
            seen_literals[a] = b
            if a != b: literals[str(a)] = b
            return True
        if type(a) in (int,Fraction) and type(b) in (int,Fraction): return a == b
        return type(a) is type(b) and a == b
    ok = walk(left,right)
    if ok and destination is not None:
        destination.update(bindings)
    return {"compatible":ok,"variables":mapping,"literals":literals,"differences":differences}
