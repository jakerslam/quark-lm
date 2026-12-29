"""Local leaf updates for a controlled, single-writer trajectory, outside production."""
from bisect import bisect_left, insort
from experiment import *
from experiment import _make_learner, _all_3node_graphs
from secondary import run


def atom_rank(a):
    return len(r._extract_conjuncts(a.args[1])),r._rel_ast_size(a),a.pretty()


def family_rank(item):
    g,members=item
    return -len(members),r._rel_ast_size(g),g.pretty()


class Trial:
    """Restrict mutations to named, unique leaf compounds with no incoming edges."""
    def start(self,l):
        self.query=req(atom(path('++')),_all_3node_graphs(),8)
        self.cache,cold=view(l,self.query)
        self.v=self.cache['','R'][1]
        begin=ms()
        self.ids=sorted(l.graph.lib.tokens)
        assert len(self.ids)==len(self.v['atom_exprs'])
        self.posts=defaultdict(set)
        for a,gs in self.v['norm_implies'].items():
            for g in gs:
                self.posts[g].add(a)
                if g in self.v['atom_set']:
                    self.posts[g].add(g)
        self.v['shared_prereqs'][:]=[(p,self.posts[p]) for p,_ in self.v['shared_prereqs']]
        l.dep_ledger._ensure_cert_lookup_indexes()
        self.result=dict(cold_ms=cold,aux_ms=ms()-begin,rows=[])

    def update(self,l,tid,remove=False):
        begin=ms()
        v=self.v
        a=canon(l.graph.lib.tokens[tid].template)
        assert l.graph.lib.authorized(tid)!=remove
        assert a not in self.posts and a.args[1].op=='INTER'
        order=v['ordered_atoms']
        if remove:
            i=bisect_left(self.ids,tid)
            assert self.ids.pop(i)==tid and v['atom_exprs'].pop(i)==a
            assert order.pop(bisect_left(order,atom_rank(a),key=atom_rank))==a
            v['atom_set'].remove(a)
            del v['atom_comps_map'][a]
            goals=v['norm_implies'].pop(a)
        else:
            assert a not in v['atom_set']
            i=bisect_left(self.ids,tid)
            self.ids.insert(i,tid)
            v['atom_exprs'].insert(i,a)
            insort(order,a,key=atom_rank)
            v['atom_set'].add(a)
            v['atom_comps_map'][a]=tuple(atom(c) for c in r._extract_conjuncts(a.args[1]))
            # Require an already-maintained per-token certificate index.
            assert l.dep_ledger._certs_by_tid is not None
            certs=l.dep_ledger._certs_by_tid[tid]
            assert all(c['status']=='verified' and not c['scope'] and not c['proof_deps']
                       and r.decode(c['canon_premise'])==a for c in certs)
            goals={r.decode(c['goal']) for c in certs}
            assert goals and all(g not in v['norm_implies'] for g in goals)
            v['norm_implies'][a]=goals
        families=v['shared_prereqs']
        for g in goals:
            members=self.posts[g]
            if len(members)>=2:
                idx=bisect_left(families,family_rank((g,members)),key=family_rank)
                assert families.pop(idx)[0]==g
            if remove:
                members.remove(a)
            else:
                members.add(a)
                if g in v['atom_set']:
                    members.add(g)
            if len(members)>=2:
                insort(families,(g,members),key=family_rank)
        # Publish only after the controlled mutation, never reuse across arbitrary revisions.
        tag=(l.graph.lib._rev,l.dep_ledger._rev,l.graph._domains_rev,True,True,True)
        self.cache['','R']=tag,v
        delta=ms()-begin
        l._rel_org_cache=self.cache
        t=ms()
        actual=l.resolve(self.query)
        query_ms=ms()-t
        assert actual['org_cache_hit']
        l._rel_org_cache={}
        t=ms()
        expected=l.resolve(self.query)
        cold=ms()-t
        assert not expected['org_cache_hit']
        assert {**expected,'org_cache_hit':True}==actual
        assert l._rel_org_cache==self.cache
        l._rel_org_cache=self.cache
        self.result['rows'].append(dict(id=tid,remove=remove,delta_ms=delta,warm_ms=query_ms,
                                        rebuild_query_ms=cold,goals=len(goals)))


if __name__=='__main__':
    small=Trial()
    acquired=run(small)
    assert all(a['exact'] and a['errors']==0 for a in acquired)
    print('small passed',file=sys.stderr)
    parts=diverse(1004)
    l=_make_learner()
    for i in range(1000):
        insert(l,i,parts[i])
    trial=Trial()
    trial.start(l)
    for i in range(1000,1004):
        tid,_=insert(l,i,parts[i])
        trial.update(l,tid)
    l.graph.lib.tokens[tid].epistemic_status='contradicted'
    trial.update(l,tid,True)
    l.graph.lib.tokens[tid].epistemic_status='validated'
    trial.update(l,tid)
    # An unhandled scope revision must miss and use normal production rebuilding.
    l.dep_ledger.scopes[tid]='outside'
    assert not l.resolve(trial.query)['org_cache_hit']
    print(json.dumps(dict(acquired=small.result,wide=trial.result),indent=1))
