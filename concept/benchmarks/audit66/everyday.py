"""Manual encodings only. All synthesis uses the unchanged resolve interface."""
from itertools import product
import json
from ..autoresearch_cycle66 import ConsolidatingLearner as Learner, E
from concept.tokens.recursive_library import run_expression
from concept.tokens.relations import eval_rel_token


def run():
    learner = Learner(incremental=True)
    numbers = [(2, 5, 3, 13), (4, 7, 2, 30), (3, 6, 4, 22), (5, 3, 1, 16),
               (1, 9, 5, 14), (6, 2, 5, 17)]
    numeric = [(dict(a=a, b=b, c=c), y) for a, b, c, y in numbers]
    bits = list(product((False, True), repeat=3))
    logic = [(dict(zip("abc", v)), bool(y)) for v, y in zip(bits, (0,0,0,0,0,1,1,1))]
    logic = logic[1:7] + [logic[0], logic[-1]]
    requests = [dict(domain=d, demos=rows[:-2], held=rows[-2:], names=("a", "b", "c"))
                for d, rows in (("number", numeric), ("logic", logic))]
    nodes = set("abcd")
    requests.append(dict(input_rel_name="R", max_depth=2,
        pos_graphs=[(nodes, set()), (nodes, set(["ab", "ba"])),
                    (nodes, set(["ab", "ba", "bc", "cb"]))],
        neg_graphs=[(nodes, {"ab"}), (nodes, {"ab", "ba", "bc"}), (nodes, {"ab","bc","ca"})],
        validation_graphs=[(set("abcde"), {"ad","da","ec","ce"}, True),
                           (set("abcde"), {"ad","da","ec"}, False)]))
    for k in ("pos_graphs", "neg_graphs", "validation_graphs"):
        requests[-1][k] = [(ns, set(map(tuple, es)), *b) for ns, es, *b in requests[-1][k]]
    outcomes = [learner.resolve(req) for req in requests]
    fork = Learner.restore(learner.serialize())
    result = {}
    for i, (name, req, response) in enumerate(zip(("rental", "entry", "swaps"), requests, outcomes)):
        tid = response.get("token_id") or response.get("statement_id")
        row = result[name] = dict(status=response["status"], work=response.get("work", response.get("exams")))
        if name == "entry":
            row["first_fit"] = response
            expr, work = Learner(incremental=True).solve(logic, ("a","b","c"), domain="logic")
            row["full_table_unverified"] = expr.pretty() if expr else None
            row["leave_one_out"] = [Learner(incremental=True).resolve(dict(req, demos=logic[:j]+logic[j+1:], held=[logic[j]]))["status"] for j in range(8)]
        if not tid:
            continue
        row["formula"] = fork.graph.lib.tokens[tid].template.pretty()
        if i < 2:
            expr = E("CALL", (tid, *(E("VAR", (key,)) for key in "abc")))
            def predict(env):
                return run_expression(expr, env, fork.graph.lib, req["domain"])
            audit = ([(dict(a=a, b=b, c=c), a*b+c) for a,b,c in product((0,7,12), (3,8,10), (0,4,12))]
                     if i == 0 else logic)
            checks = [predict(env) == y for env, y in audit]
            row["example"] = str(predict(dict(a=7,b=8,c=4) if not i else dict(a=True,b=True,c=False)))
        else:
            checks = []
            ns = set("abcdef")
            for mask in range(64):
                pairs = list(product("abc", repeat=2))
                edges = {e for j,e in enumerate(x for x in pairs if x[0] != x[1]) if mask >> j & 1}
                edges.update({("d","e"), ("e","d")})
                checks.append(eval_rel_token(fork,tid,edges,ns) == all((b,a) in edges for a,b in edges))
            row["example"] = eval_rel_token(fork,tid,{("a","b"),("b","a"),("b","c")},ns)
        repeat = fork.resolve(req)
        row.update(correct=sum(checks), checked=len(checks), repeat=repeat["status"])
        if i == 0:
            row["repeat_response"] = repeat
            row["last_event"] = fork.events[-1]
            row["changed_tariff"] = dict(expected=4+5*8, actual=int(predict(dict(a=7,b=8,c=4))))
        if i == 2:
            # Each person needs *some* outgoing and incoming cover, versus mutual pairs.
            cycle = {("a","b"),("b","c"),("c","a")}
            row["rotating_cover"] = eval_rel_token(fork,tid,cycle,set("abc"))
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
