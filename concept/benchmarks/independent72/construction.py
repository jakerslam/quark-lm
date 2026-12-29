"""Independent native construction test. No discovery, program or target term supplied."""
from .ladder import c,r,ROOT,Random,product,patch,now,json,E,R


def tasks(small=False):
    rng = Random(72978)
    def examples(n):
        ns = set(range(n))
        samples = [{(i,i+1) for i in range(j)} for j in range(1,n)]
        for i in range(80):
            p = rng.choice((.05,.10,.18,.3,.55))
            e = {(x,y) for x,y in product(ns,repeat=2) if rng.random()<p}
            samples.append(e if i%4 else e|c._conv(e))
        return [(ns,set(e)) for e in dict.fromkeys(map(frozenset,samples))]
    train = examples(10)+c._all_3node_graphs()
    val,test = examples(11),examples(13)
    if not small:
        def chains(n):
            return [(set(range(n)),{(i,i+1) for i in range(k)}) for k in range(1,n)]
        train = chains(26)+train
        val = chains(27)+val
        test = chains(31)+test
    for family in ("reverse","shared_origin","shared_destination","cube"):
        def label(e,k):
            a = e
            for _ in range(k):
                a = c._join(a,a)
            lhs = {"reverse":lambda:c._conv(a),"shared_origin":lambda:c._join(c._conv(a),a),
                   "shared_destination":lambda:c._join(a,c._conv(a)),
                   "cube":lambda:c._join(c._join(a,a),a)}[family]()
            return lhs<=a
        yield family,[[(n,e,label(e,k)) for n,e in train] for k in range(4)],[
            [(n,e,label(e,k)) for n,e in val] for k in range(4)],[
            [(n,e,label(e,k)) for n,e in test] for k in range(4)]


def reconstruct(lr,train,val):
    # Same primitive predicates and every unary substitution through three levels.
    # No acquired tokens. Share exact program evaluations within each graph.
    terms = [x for x in r._generic_rel_terms("R",2,max_nodes=4) if x!=R and x.op!="ID"]
    roots = [E("SUBSET",(x,R)) for x in r._generic_rel_terms("R",2) if x!=R and x.op!="ID"]
    caches = [{} for _ in train]
    seen = set()
    exams = 0
    for depth in range(4):
        for path in product(terms,repeat=depth):
            x = R
            for step in path:
                x = r.subst_rel(x,"R",step)
            for root in roots:
                pred = r.subst_rel(root,"R",x)
                if pred in seen:
                    continue
                seen.add(pred)
                exams += 1
                if all(r._eval_rel(pred,{"R":e},n,cache,None)==y
                       for cache,(n,e,y) in zip(caches,train)):
                    if all(r.eval_rel_expr(pred,{"R":e},n)==y for n,e,y in val):
                        tid,_,_ = r._promote_rel_token(lr,pred,"R",sum(y for _,_,y in train))
                        return dict(status="reconstructed",token_id=tid,exams=exams)
                    return dict(status="failed_verification",exams=exams)
    return dict(status="unknown",exams=exams)


def run(data,arm):
    family,trains,vals,tests = data
    start = now()
    lr = c.ConsolidatingLearner(incremental=True)
    lr.resolve({})
    waves = []
    previous = None
    for i,(train,val,test) in enumerate(zip(trains,vals,tests)):
        req = dict(pos_graphs=[(n,e) for n,e,y in train if y],
                   neg_graphs=[(n,e) for n,e,y in train if not y],
                   input_rel_name="R",max_depth=2,validation_graphs=val)
        if arm=="rebuild":
            ans = reconstruct(lr,train,val)
        else:
            get = r.rel_tokens_in_lib
            def visible(*args,**kwargs):
                tokens = get(*args,**kwargs)
                if arm=="parent_only":
                    return [t for t in tokens if t.immutable_id==previous]
                if arm=="cold":
                    return []
                if arm=="remove"+str(i):
                    return [t for t in tokens if t.immutable_id!=previous]
                return tokens
            with patch.object(r,"rel_tokens_in_lib",visible):
                ans = lr.resolve(req)
        tid = ans.get("statement_id") or ans.get("token_id")
        lr = c.ConsolidatingLearner.restore(lr.serialize())
        expr = lr.graph.lib.tokens[tid].template if tid else None
        passed = bool(tid and lr.graph.lib.authorized(tid) and
                      all(r.eval_rel_expr(expr,{"R":e},n)==y for n,e,y in test))
        waves.append(dict(status=ans["status"],passed=passed,tid=tid,exams=ans["exams"],
                          expr=expr.pretty() if expr else None,
                          uses_previous=bool(previous and previous==ans.get("token_id") and
                                             ans.get("statement_id")),ms=(now()-start)/1e6))
        previous = tid
    return dict(family=family,arm=arm,waves=waves,proofs=len(lr.dep_ledger.proof_certs))


if __name__=="__main__":
    import sys
    for data in tasks("--small" in sys.argv):
        arms = (["parent_only"] if "--parent" in sys.argv else
                ["native","cold","rebuild","remove1","remove2","remove3"])
        for rep in range(3):
            for arm in arms[rep:]+arms[:rep]:
                print(json.dumps(dict(rep=rep,**run(data,arm))),flush=True)
