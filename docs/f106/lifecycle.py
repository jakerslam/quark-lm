"""Matched cold/warm loading, local revision and partial-binding checks."""
from activation import Moves,build,reproduce
from domain import generate,library_for
from domain_oracle import oracle
from dataclasses import replace
from time import process_time_ns as clock
from collections import Counter,defaultdict
from library import Library,load_model
import pickle

class IndexedEager:
    def __init__(self,case,library):
        self.search,self.moves=build(case,library,"eager")
        self.previous=self.search.candidates
        self.postings=defaultdict(list)
        for action in self.search.problem.actions:
            if action.name.startswith("edge "):
                self.postings[tuple(dict(action.requires)[i] for i in range(4))].append(action)
        self.search.candidates=self.candidates
    def candidates(self,values):
        # Nonmovement actions still use the original room/object postings.
        index=self.search.index
        for i,value in enumerate(values):
            if value is None:
                for (slot,_),actions in index.items():
                    if slot==i:
                        yield from (a for a in actions if not a.name.startswith("edge "))
            else:
                yield from (a for a in index.get((i,value),()) if not a.name.startswith("edge "))
        yield from self.search.unconditional
        yield from self.postings.get(tuple(values[:4]),())

def main():
    package=load_model("phase2").export(["spatial.rectangle","temporal.window","objects.admissible","math.balance","math.sub"])
    start=clock()
    validation=Library()
    validation.import_records(package)
    startup=clock()-start
    costs=Counter()
    revisions=0
    retained_rows=invalidated_rows=0
    for seed in range(10800,10848):
        case=generate("resource",seed)
        for mode in ("cold","warm","eager-index"):
            start=clock()
            lib=load_model("phase2") if mode=="cold" else validation
            if mode=="eager-index":
                control=IndexedEager(case,lib)
                search=control.search
            else:search,_=build(case,lib,"demand")
            answer=search.run(10000)
            assert answer[:2]==oracle(case)
            if answer[0]=="solved":assert reproduce(search,case,lib,answer[2])==answer[1]
            costs[mode]+=clock()-start
        # Cold restore retains the manifest and reruns authoritative verification.
        start=clock()
        data=pickle.dumps(package)
        restored=Library()
        restored.import_records(pickle.loads(data))
        costs["export / verify restore"]+=clock()-start
        a,b=case.edges[0],case.edges[1:]
        edited=replace(case,edges=((*a[:3],1,*a[4:]),*b))
        original,old=build(case,validation,"lifted")
        original.run(10000)
        revised,new=build(edited,validation,"lifted")
        start=clock()
        # Row dependency is its bound source. Reject all cached action sets from
        # that source. Scalar results depend on immutable definitions and args.
        new.cache={key:actions for key,actions in old.cache.items() if key[1]!=a[1]}
        new.calls=old.calls.copy()
        retained_rows+=len(new.cache)
        invalidated_rows+=len(old.cache)-len(new.cache)
        answer=revised.run(10000)
        costs["scope reuse / revision"]+=clock()-start
        fresh,_=build(edited,validation,"lifted")
        assert answer[:2]==fresh.run(10000)[:2]==oracle(edited)
        if answer[0]=="solved":assert reproduce(revised,edited,validation,answer[2])==answer[1]
        revisions+=1
        # Partial join agrees exactly with selecting bindings from full grounding.
        full=Moves(case,validation,"eager")
        expected={x.name for x in full.partial(None,None,None,None) if dict(x.requires)[1]==a[1] and dict(x.requires)[2]==0}
        assert expected=={x.name for x in full.partial(None,a[1],0,None)}
    print("one-time validated session ms",startup/1e6,"package bytes",len(data))
    print("mean CPU ms",{k:round(v/48e6,5) for k,v in sorted(costs.items())})
    print("revision checks",revisions,"retained keys",retained_rows,"invalidated keys",invalidated_rows,"partial joins",revisions)
if __name__=="__main__":main()
