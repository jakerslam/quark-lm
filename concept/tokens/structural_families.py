"""Discover parameterized families from independently verified source programs."""
from concept.tokens.abstraction import FamilyIndex
from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary
from concept.quantitative.bottom_up_synth import validate_and_register_token


def discover_families(graph):
    # Reuse the Cycle 28 family learner on expanded, verified source programs.
    # The temporary source tokens never enter the persistent library.
    costs={"primitive_ops":0,"calls":0}
    def charge(op,depth):
        costs["calls" if op=="CALL" else "primitive_ops"] += 1
    temp=CognitiveTokenLibrary()
    sources,validation={},{}
    for sid,source in graph.sources.items():
        if source.domain != "number" or not source.validation: continue
        body=graph.expand(source.body)
        names=body.variables() if hasattr(body,"variables") else ()
        if not names: continue
        tid="tok:temporary:"+sid
        status=validate_and_register_token(temp,tid,body,names,source.validation,
                                           provenance="verified_source",strict=True,on_op=charge)
        if status == "promoted_validated":
            sources[tid]=(names,sid)
            validation[tid]=source.validation
    index=FamilyIndex(temp)
    result=index.discover(sources,validation,on_op=charge)
    added=[]
    for fid,family in index.families.items():
        tok=temp.tokens[fid]
        graph.validate_tree(tok.template,"number",set(tok.param_names))
        if fid in graph.lib.tokens: continue
        graph.lib.register(tok)
        graph.domains[fid]="number"
        graph.events.append({"kind":"family_discovered","token":fid,
                             "members":{v["role"]:v["binding"] for v in family.members.values()},
                             "dependencies":list(tok.dependencies)})
        added.append(fid)
    return {"added":added,"groups_considered":result["groups_considered"],"costs":costs}
