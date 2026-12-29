"""Incremental transitive closure over an append-only batch of verified implications."""
from bisect import bisect_left, insort
from incremental import family_rank
from experiment import *
from secondary import run


class Propagation:
    def start(self,l,query):
        self.cache,cold=view(l,query)
        self.v=self.cache['','R'][1]
        self.old=len(l.dep_ledger.proof_certs)
        t=ms()
        self.forward=defaultdict(set)
        self.reverse=defaultdict(set)
        # Initial acquisition creates direct edges to primitives only.
        edges=self.v['norm_implies']
        for a,gs in edges.items():
            for g in gs:
                assert g not in edges
                self.forward[a].add(g)
                self.reverse[g].add(a)
        self.posts={p:set(m) for p,m in self.v['shared_prereqs']}
        self.v['shared_prereqs'][:]=[(p,self.posts[p]) for p,_ in self.v['shared_prereqs']]
        self.report=dict(cold=cold,aux=ms()-t)

    def finish(self,l,queries):
        t=ms()
        v=self.v
        changed=set()
        propagated=0
        certs=l.dep_ledger.proof_certs[self.old:]
        for c in certs:
            assert c['status']=='verified' and not c['scope'] and not c['proof_deps']
            assert l.graph.lib.authorized(c['premise_id'])
            a=canon(l.graph.lib.tokens[c['premise_id']].template)
            g=r.decode(c['goal'])
            assert a in v['atom_set'] and g in v['atom_set']
            v['norm_implies'].setdefault(a,set()).add(g)
            # Every newly reachable path passes through this edge.
            parents=self.reverse[a]|{a}
            children=self.forward[g]|{g}
            for p in parents:
                for child in children-self.forward[p]-{p}:
                    self.forward[p].add(child)
                    self.reverse[child].add(p)
                    propagated+=int(p!=a or child!=g)
                    changed.add(child)
        families=v['shared_prereqs']
        for g in changed:
            if g in self.posts:
                i=bisect_left(families,family_rank((g,self.posts[g])),key=family_rank)
                assert families.pop(i)[0]==g
            self.posts[g]=self.reverse[g]|{g}
            insort(families,(g,self.posts[g]),key=family_rank)
        tag=(l.graph.lib._rev,l.dep_ledger._rev,l.graph._domains_rev,True,True,True)
        self.cache['','R']=tag,v
        delta=ms()-t
        l._rel_org_cache=self.cache
        warm=[l.resolve(q) for q in queries.values()]
        l._rel_org_cache={}
        start=ms()
        reference=[l.resolve(q) for q in queries.values()]
        cold=ms()-start
        assert self.cache==l._rel_org_cache
        assert all(x['org_cache_hit'] for x in warm)
        assert warm==[{**x,'org_cache_hit':True} for x in reference]
        self.report.update(new=len(certs),changed_families=len(changed),propagated=propagated,
                           delta_ms=delta,rebuild_with_two_queries=cold)


if __name__=='__main__':
    trial=Propagation()
    stats=run(edge_trial=trial)
    print(json.dumps(dict(propagation=trial.report,secondary=stats),indent=1))
