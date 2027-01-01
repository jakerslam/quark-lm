"""Resolve explicitly declared quantity roles using the canonical evaluator."""
from collections import defaultdict
from pathlib import Path
import json
from model import load, validate_value, decode

def catalog(model, rows=None):
    if rows is None:
        rows=json.loads(Path(__file__).with_name("roles.json").read_text())
    rules={}
    kinds={}
    for out,name,*inputs in rows:
        spec=model.records[name]
        if out in rules or len(inputs)!=len(spec["inputs"]):
            raise ValueError("duplicate producer or mismatched arity")
        rules[out]=name,inputs
        for role,kind in zip([out,*inputs],[spec["output"],*spec["inputs"]]):
            if kinds.setdefault(role,kind)!=kind:
                raise ValueError("incompatible role")
    return rules,kinds

def formulate(model, request, registry=None):
    rules,kinds=catalog(model) if registry is None else registry
    goal=request["objective"]
    if goal not in rules:
        return dict(status="unsupported",requirement=goal)
    facts=defaultdict(list)
    identities=set()
    for f in request["facts"]:
        key,role,kind,value=(f[k] for k in ("id","role","type","value"))
        if type(key) is not str or key in identities or key.startswith("derived:"):
            raise ValueError("duplicate or reserved identity")
        if role is not None and type(role) is not str:
            raise ValueError("invalid role")
        identities.add(key)
        if value is not None:validate_value(kind,decode(value))
        if role in kinds and kinds[role]!=kind:raise ValueError("wrong role type")
        # Only observed leaf quantities may enter. A supplied intermediate
        # cannot bypass the declared computation or its applicability checks.
        if role in rules:raise ValueError("derived roles cannot be supplied as facts")
        facts[role].append((key,kind,value))
    bindings={}
    steps=[]
    resolved={}
    active=set()
    inspected=0
    def need(role):
        nonlocal inspected
        if role in resolved:return resolved[role]
        if role in active:raise ValueError("cyclic role dependency")
        observations=facts[role]
        if len(observations)>1:raise LookupError("ambiguous",role)
        if observations:
            key,kind,value=observations[0]
            if value is None:raise LookupError("unknown",role)
            bindings[key]=[kind,value]
        else:
            if role not in rules:raise LookupError("unknown",role)
            inspected+=1
            name,inputs=rules[role]
            active.add(role)
            args=[need(r) for r in inputs]
            active.remove(role)
            key="derived:"+role
            steps.append({"out":key,"concept":name,"in":args})
        resolved[role]=key
        return key
    try:target=need(goal)
    except LookupError as e:return dict(status=e.args[0],requirement=e.args[1],candidates=inspected)
    return dict(status="formulated",candidates=inspected,
                recipe=dict(facts=bindings,steps=steps,goals=[target]))

def solve(model, request):
    result=formulate(model,request)
    if result["status"]=="formulated":result["answer"]=model.solve(result["recipe"])
    return result

if __name__=="__main__":
    import sys
    print(json.dumps(solve(load(),json.loads(Path(sys.argv[1]).read_text())),indent=2))
