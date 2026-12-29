"""Trigger controls and cross-domain attempts via ordinary interfaces."""
from .ladder import ROOT, c, r, E, R, Counter, json, product, now, patch
from ..compounding72 import acquire,corpus
from concept.tokens.recursive_library import run_expression


def replay():
    marks = []
    orig,fn = r.derive_implication_proof,r.discover_semantic_prerequisites
    def measure(lr,*args,**kwargs):
        d = Counter()
        def count(*a,**kw):
            pf = orig(*a,**kw)
            d["calls"]+=1
            d["success"]+=bool(pf)
            return pf
        before = len(lr.dep_ledger.proof_certs)
        with patch.object(r,"derive_implication_proof",count):
            z = fn(lr,*args,**kwargs)
        marks.append(dict(before=before,after=len(lr.dep_ledger.proof_certs),
                          outer=z["proof_attempts"],**d))
        return z
    with patch.object(r,"discover_semantic_prerequisites",measure):
        out = c.run_gate3_recursive_organization()
    return [out,marks]


def autonomy():
    graphs,sets,held = corpus()
    lr = c.ConsolidatingLearner(incremental=True)
    lr.resolve({})
    for i,example in enumerate(sets["4"]):
        assert acquire(lr,str(i),example)["accepted"]
    snapshot = lr.serialize()
    goal = E("SUBSET",(E("COMP",(R,E("COMP",(R,R)))),R))
    report = {}
    for mode in ("plain","adaptive","goal_adaptive","instructed"):
        learner = c.ConsolidatingLearner.restore(snapshot)
        lib = learner.graph.lib
        cnt = Counter()
        original = r.discover_semantic_prerequisites
        def monitor(*a,**kw):
            cnt["discovery_calls"]+=1
            return original(*a,**kw)
        with patch.object(r,"discover_semantic_prerequisites",monitor):
            for i,(ns,e) in enumerate(graphs+graphs):
                req = dict(mode="select_applicable",nodes=ns,target_edges=e,target_var="R",env={},
                           adaptive_guard=mode!="plain")
                if mode in ("goal_adaptive","instructed"):
                    req.update(goal=goal,counterexample_graphs=graphs)
                if mode=="instructed" and i==0:
                    req["discover_prerequisites"]=True
                result = learner.resolve(req)
                truth = sorted(k for k,t in lib.tokens.items() if r.eval_rel_expr(t.template,{"R":e},ns))
                assert truth==result["applicable"]
                cnt["exact"]+=1
                cnt["guarded"]+=int(result.get("adaptive_used_guard",False))
                cnt["excluded"]+=result["semantic_excluded_count"]
        cnt["certificates"]=len(learner.dep_ledger.proof_certs)
        report[mode]=dict(cnt)
    return report


def domains():
    out = {}
    for kind in ("logic","iterate","powers","doubling","offset"):
        domain = "logic" if kind=="logic" else "number"
        names = tuple("abcd") if kind=="logic" else ("x",)
        for memory in (True,False):
            lr = c.ConsolidatingLearner(incremental=True)
            rows = []
            truthsets = []
            for k in range(1,5):
                if not memory:
                    lr = c.ConsolidatingLearner(incremental=True)
                def label(x):
                    if kind=="logic":
                        return all(x[:k])
                    if kind=="offset":
                        return x+k
                    if kind=="powers":
                        return x**(k+1)
                    if kind=="doubling":
                        return x**(2**k)
                    for _ in range(k):
                        x=x*x+1
                    return x
                cases = list(product((False,True),repeat=4)) if kind=="logic" else [10,0,2,3,5,7,9]
                data = [(dict(zip(names,x)) if kind=="logic" else {"x":x},label(x)) for x in cases]
                row = lr.resolve(dict(demos=data[1:],held=data[:1],names=names,domain=domain))
                if "token_id" in row:
                    tok = lr.graph.lib.tokens[row["token_id"]]
                    assert lr.graph.lib.authorized(tok.immutable_id)
                    values = [run_expression(tok.template,env,lr.graph.lib,domain) for env,_ in data]
                    assert values==[v for _,v in data]
                    if kind=="logic":
                        truthsets.append({(i,i) for i,v in enumerate(values) if v})
                rows.append(row)
            result = dict(episodes=rows)
            if memory:
                result["discovery"]=lr.resolve(dict(mode="discover_prerequisites"))
                if truthsets:
                    ns = set(range(16))
                    env = {str(i):es for i,es in enumerate(truthsets)}
                    result["manual_boolean_lift"] = [(i,j) for i,j in product(env,repeat=2)
                        if i!=j and r.eval_rel_expr(E("SUBSET",(E("REL",(i,)),E("REL",(j,)))),env,ns)]
            out[kind+("_retain" if memory else "_cold")]=result
    return out


if __name__=="__main__":
    (ROOT/"entry.json").write_text(json.dumps(dict(autonomy=autonomy(),domains=domains()),indent=2))
