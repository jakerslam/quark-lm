"""Post-failure checks of the repaired prototype. No economics or promotion test."""
from itertools import product, permutations
from collections import Counter
from fractions import Fraction
import json

from reviewer import seeds, load, power_rows, Investigation, Catalog, Rule, library, stream
from model import Model


def brute(lib):
    # Every ordered pair on a positive finite observation grid, all three
    # pairwise routes, all six candidate orders. Reuse one context throughout.
    snapshots=[{k:x for k,x in zip("vir",(v,i,r)) if x is not None}
               for v,i,r in product((None,17,18),(None,3),(None,6,7))]
    def wanted(s):
        if len(s)<2:return ("unknown",None)
        if len(s)==3 and s["v"]!=s["i"]*s["r"]:return ("inconsistent",None)
        if "v" in s and "i" in s:return ("value",s["v"]*s["i"])
        if "v" in s:return ("value",Fraction(s["v"]**2,s["r"]))
        return ("value",s["i"]**2*s["r"])
    outcomes=Counter()
    for seq in permutations(power_rows()):
        cat=Catalog(lib,seq,"incremental")
        for x,y in product(snapshots,repeat=2):
            engine=Investigation(cat)
            engine.update(x,11)
            assert engine.need("draw")==wanted(x)
            engine.update(y,11)
            result=engine.need("draw")
            assert result==wanted(y),(x,y,result)
            outcomes[result[0]]+=1
    print("incremental ordered-pair transitions",sum(outcomes.values()),dict(outcomes))


def restore(lib):
    # Rebuild the canonical library, producer rows and strategy indexes.
    other=Model(json.loads(json.dumps(lib.export())))
    snapshots=0
    for family,regime in product(("electric","flow"),("unrelated","crowded","wide")):
        raw=library(family,1000,regime,len(lib.records))
        saved=json.dumps([[r.output,r.context,r.inputs,r.operation] for r in raw])
        rows=[Rule(output,ctx,tuple(keys),op) for output,ctx,keys,op in json.loads(saved)]
        for mode in ("scan","role","composite","incremental"):
            engine=Investigation(Catalog(other,rows,mode))
            for facts,ctx,goals,expected in stream(family,seeds[0]):
                engine.update(facts,ctx)
                assert [engine.need(g) for g in goals]==expected
                snapshots+=1
    print("restored full-stream snapshots",snapshots)


if __name__=="__main__":
    lib=load()
    brute(lib)
    restore(lib)
