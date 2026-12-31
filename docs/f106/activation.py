"""Deferred binding of the spatial movement relation."""
from dataclasses import replace
from collections import defaultdict, Counter
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "c105"))
from domain import Action, compile_case
from planner import Search

class Moves:
    def __init__(self, case, library, mode):
        self.case, self.library, self.mode = case, library, mode
        self.counts = Counter()
        self.edges = defaultdict(list)
        self.cache = {}
        self.calls = {}
        # Unweighted backward closure relaxes all geometry, resources and timing.
        pending = [5]
        self.relevant = {5}
        incoming = defaultdict(set)
        for _, u, v, *_ in case.edges:
            incoming[v].add(u)
        for v in pending:
            new = incoming[v] - self.relevant
            self.relevant.update(new)
            pending.extend(new)
        if case.inspect or any(e[3] is None for e in case.edges):
            # Preserve detours via the inspection room.
            self.relevant.update(incoming)
        for edge in case.edges:
            if mode != "demand" or edge[2] in self.relevant:
                self.edges[edge[1]].append(edge)
        self.counts["edges_indexed"] = sum(map(len,self.edges.values()))

    def evaluate(self, name, *args):
        if self.mode in ("lifted","demand"):
            key = name,args
            if key not in self.calls:
                self.counts["expression_executions"] += 1
                self.calls[key] = self.library.call(name,*args)
            return self.calls[key]
        self.counts["expression_executions"] += 1
        return self.library.call(name,*args)

    def bind(self, i, u, axis, fuel):
        for eid,_,v,width,dt,energy,first,last in self.edges.get(u, ()):
            self.counts["candidate_bindings"] += 1
            if energy>fuel:
                continue
            if width is not None and not self.evaluate("spatial.fit", *self.case.objects[i],axis,width):
                continue
            remaining = self.evaluate("math.sub",fuel,energy) if energy else fuel
            pre=((1,u),(0,i),(2,axis),(3,fuel))
            if width is None:
                pre+=((6,1),)
            self.counts["constructed"] += 1
            yield Action(f"edge {eid} {i} {axis} {fuel}",pre,((1,v),(3,remaining)),dt,first,last)

    def partial(self, i, u, axis, fuel):
        """Unknown bindings yield hypotheses, never verified actions by themselves."""
        def domain(value, choices):
            return choices if value is None else (value,)
        for room in domain(u,self.edges):
            for obj in domain(i,range(len(self.case.objects))):
                if obj==-1:
                    continue
                for rotation in domain(axis,(0,1)):
                    for energy in domain(fuel,range(self.case.fuel+1)):
                        yield from self.bind(obj,room,rotation,energy)

    def at(self, values):
        i,u,axis,fuel,*_=values
        if i==-1:
            return ()
        key=i,u,axis,fuel
        if self.mode=="lifted":
            if key not in self.cache:
                self.cache[key]=tuple(self.partial(*key))
            return self.cache[key]
        return self.partial(*key)

class Activated(Search):
    def __init__(self, problem, moves):
        self.moves=moves
        super().__init__(problem,protect=False)
    def candidates(self, values):
        yield from super().candidates(values)
        yield from self.moves.at(values)

def build(case, lib, mode):
    moves=Moves(case,lib,mode)
    fixed=compile_case(replace(case,edges=()),lib)
    if any(e[3] is None for e in case.edges):
        fixed=replace(fixed,initial=(*fixed.initial[:-1],None))
    if mode.startswith("eager"):
        materialized=tuple(moves.partial(None,None,None,None))
        return Search(replace(fixed,actions=fixed.actions+materialized),protect=False),moves
    return Activated(fixed,moves),moves

def reproduce(search, case, lib, path):
    from reference import replay
    # Rebuild only the witness bindings, under the original snapshot and laws.
    names=set(path)
    actions={a.name:a for a in search.problem.actions if a.name in names}
    edges={edge[0]:edge for edge in case.edges}
    moves=Moves(case,lib,"lazy")
    for name in names-actions.keys():
        _,eid,i,axis,fuel=name.split()
        u=edges[int(eid)][1]
        actions[name]=next(a for a in moves.bind(int(i),u,int(axis),int(fuel)) if a.name==name)
    return replay(replace(search.problem,actions=tuple(actions.values())),path)
