from run import *
from concept.ontology.registry import build_genesis_registry
from concept.ontology.schema import RelationshipEdge,RelationType
from concept.operators.sets import ConceptualSetEngine
from concept.operators.logic import detect_contradictions,query_truth,multi_hop_reachable
from concept.operators.geometry_topo import sphere_fits_in_box,box_volume,has_cycle_directed

g=build_genesis_registry()
sets=ConceptualSetEngine(g)
data={u:c.primitive_ids for u,c in g.concepts.items()}
for cid,props in data.items():
    desc,ok=sets.exact_minimal_description(cid)
    if ok:
        assert sets.intersection(*desc)=={cid}
        from itertools import combinations
        assert all(len(sets.intersection(*sub))>1 for i in range(1,len(desc)) for sub in combinations(props,i))
    print(cid,desc,ok)
p=sorted(x.uid for x in g.primitives.all_primitives())
for a in p:
    for b in p:
        assert sets.intersection(a,b)=={k for k,v in data.items() if {a,b}<=v}
        assert sets.union(a,b)=={k for k,v in data.items() if {a,b}&v}
        assert sets.difference(a,b)=={k for k,v in data.items() if a in v and b not in v}
print('set pairs',len(p)**2)
a,b,c=p[:3]
item=ConceptEntry('s','s','1',SemanticClass.ENTITY,primitive_ids={a},negative_primitive_ids={a,b})
assert [query_truth(item,x) for x in (a,b,c)]==[TruthStatus.DISPUTED,TruthStatus.FALSE,TruthStatus.UNKNOWN]
assert detect_contradictions(item)==[a]
g=ConceptRegistry()
g.add_concept(item)
g.add_rule(Rule('r','r',(a,),forbidden_primitives=(c,),consequence_primitive=b,status=TruthStatus.TRUE))
print('disputed antecedent, missing blocker and explicitly false consequent',g.derive_for_concept('s'))
assert not g.derive_for_concept('s',{c})
g.add_edge(RelationshipEdge('s',RelationType.REQUIRES,'t'))
g.add_edge(RelationshipEdge('t',RelationType.REQUIRES,'u'))
g.add_edge(RelationshipEdge('s',RelationType.CONTRADICTS,'u'))
edges=[(e.source_id,e.target_id) for e in g.edges if e.relation==RelationType.REQUIRES]
print('typed one-hop',len(g.neighbors('s',RelationType.REQUIRES)),'untyped',len(g.neighbors('s')))
assert multi_hop_reachable(edges,'s','u') and not multi_hop_reachable(edges,'u','s')
assert not has_cycle_directed(['s','t','u'],edges)
assert box_volume(2,3,4)==24 and sphere_fits_in_box(1,(2,3,4))
for d in depths:
    g,c,goal,ids,plan=make(123,d,max(10,d))
    baseline=solve(g,{c},goal,ids,plan,'oracle')
    g.primitives=None
    g.concepts['q'].address=''
    assert solve(g,{c},goal,ids,plan,'oracle')['rounds']==baseline['rounds']
    g.rules={}
    assert not solve(g,{c},goal,[],[],'all')['hit']
print('depth ablations passed')
