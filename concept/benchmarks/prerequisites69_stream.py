"""Tighter direct incidence control. Charge discovery against a long stream."""
from .prerequisites69_control import ROOT, b, json, Random, now, median


def select(e,n,check,active):
    rows,cols,full = g = b.pack(e,n)
    hits = 0
    if check is None or check(g):
        if not e:
            hits |= 1
        if all(x==y for x,y in e):
            hits |= 2
        patterns = set(rows)
        if len(patterns)==1:
            hits |= 8
        patterns.discard(0)
        if len(patterns)<=1:
            hits |= 4
            if not patterns or full in patterns:
                hits |= 16
    if rows == cols:
        hits |= 32
    if all(x.bit_count()<=1 for x in rows):
        hits |= 64
    return hits & active


def run(long=False):
    learner = b.c.ConsolidatingLearner.restore((ROOT/"learner.json").read_text())
    lib = learner.graph.lib
    preds = [b.canon(lib.tokens[str(i)].template) for i in range(len(lib.tokens))]
    assert preds == [b.canon(t.template) for t in b.library().graph.lib.tokens.values()]
    goal,covered = b.restore_rules(preds,(ROOT/"proofs.json").read_text())
    assert covered == frozenset(range(5))
    guard = b.compile_rows([goal])[0]
    controls = [None,guard]
    def truth(e,n):
        return sum(1<<i for i,p in enumerate(preds) if b.eval_rel_expr(p,{"R":e},set(range(n))))
    for e in b.graphs():
        expected = truth(e,3)
        assert all(select(e,3,g,127)==expected for g in controls)
    n = 17
    rng = Random(69709)
    def sample(rich):
        if rich:
            a,d = [{x for x in range(n) if rng.random()<.4} for _ in range(2)]
            return rng.choice([set(),{(i,i) for i in a},set(b.product(a,d)),
                               set(b.product(a,range(n))),set(b.product(range(n),d))])
        return b.c._draw(rng,n,1/n)[1]
    def timed(inputs,g):
        start = now()
        active = sum(1<<i for i in range(len(preds)) if lib.authorized(str(i)))
        output = [select(e,n,g,active) for e in inputs]
        return (now()-start)/1e6,output
    rows = []
    for pct in (() if long else (0,1,5,10,25,50,100)):
        batch = [sample(rng.randrange(100)<pct) for _ in range(2048)]
        expected = [truth(e,n) for e in batch]
        times = [[],[]]
        for rep in range(10):
            for i in (rep%2,1-rep%2):
                ms,got = timed(batch,controls[i])
                assert got==expected
                times[i].append(ms)
        rows.append(dict(rich_pct=pct,matched=sum(bool(y) for y in expected),
                         ms=times,median_ms=list(map(median,times))))
    # Fresh batches. Primitive bitmap parity on every binding. Direct oracle above.
    totals = [0.,0.]
    hits = 0
    batches = 640 if long else 256
    checkpoints = []
    if long:
        rng = Random(69810)
    for j in range(batches):
        batch = [sample(False) for _ in range(2048)]
        out = []
        for i in (j%2,1-j%2):
            ms,got = timed(batch,controls[i])
            totals[i] += ms
            out.append(got)
        assert out[0]==out[1]
        hits += sum(bool(y) for y in out[0])
        if long and (j+1)%64 == 0:
            checkpoints.append(dict(bindings=(j+1)*2048,ms=list(totals),matched=hits))
    if long:
        return dict(checkpoints=checkpoints)
    return dict(rows=rows,stream=dict(bindings=256*2048,matched=hits,ms=totals))


if __name__ == "__main__":
    import sys
    long = "--long" in sys.argv
    (ROOT/("long.json" if long else "stream.json")).write_text(json.dumps(run(long),indent=2))
