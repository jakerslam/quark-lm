"""Measure whether causal forks produce a subsequent independently validated acquisition.

This follow-through replays the same ordinary trajectories and extends each fork
with downstream promotion. It does not replace the preregistered search gate.
"""
from copy import deepcopy
import time

from concept.benchmarks.cycle30_campaign import initial_states, solve, acquire
from concept.benchmarks.cycle30_tasks import workloads, stream, confirmation, confirmation_v2


def run():
    rows=[]
    states_saved=[]
    from pathlib import Path
    import hashlib
    from concept.tokens.constructive_reasoner import ConsolidatingLearner
    docs=Path(__file__).resolve().parents[2]/"docs"
    for confirm,seeds in ((0,(3001,3002,3003)),(1,(3101,3102,3103)),(2,(3201,3202,3203))):
        challenges=confirmation_v2()[1] if confirm==2 else confirmation()[1] if confirm else workloads()[3]
        for seed in seeds:
            states,_=initial_states(seed)
            state=states["E_learning"]
            tasks=stream(seed)
            previous=0
            for checkpoint in (0,10,30,100):
                for j in range(previous,checkpoint):
                    task=tasks[j]
                    d,h=task.samples(seed*2000+j)
                    out,expr=solve("E_learning",state,task,d,h)
                    token=acquire(state,task,expr,h) if out["correct"] else None
                    if token and len(state.events)%6==0: state.consolidate()
                previous=checkpoint
                for i,(level,first,second) in enumerate(challenges):
                    fork,control=deepcopy(state),deepcopy(state)
                    before=set(fork.graph.lib.tokens)
                    d,h=first.samples((seed+checkpoint)*100+i)
                    dd,hh=second.samples((seed+checkpoint)*100+i+50)
                    results={}
                    for label,learner,allow in (("fork",fork,True),("control",control,False)):
                        start=time.perf_counter()
                        initial,expr=solve("E_learning",learner,first,d,h)
                        token=acquire(learner,first,expr,h) if allow and initial["correct"] else None
                        if token: learner.consolidate()
                        initial_seconds=time.perf_counter()-start
                        out,expr=solve("E_learning",learner,second,dd,hh)
                        t=time.perf_counter()
                        downstream_token=acquire(learner,second,expr,hh) if out["correct"] else None
                        if downstream_token: learner.consolidate()
                        promotion_seconds=time.perf_counter()-t
                        results[label]={"initial_correct":initial["correct"],"initial_token":token,
                            "downstream_correct":out["correct"],"downstream_token":downstream_token,
                            "executed_initial":bool(token and token in out["calls"] and token not in before),
                            "downstream_work":out["work"],"initial_seconds":initial_seconds,
                            "downstream_search_seconds":out["seconds"],
                            "downstream_promotion_seconds":promotion_seconds,
                            "total_seconds":time.perf_counter()-start,
                            "validation_primitive_ops":learner.costs["validation_primitive_ops"]-state.costs["validation_primitive_ops"],
                            "validation_calls":learner.costs["validation_calls"]-state.costs["validation_calls"]}
                    f,c=results["fork"],results["control"]
                    rows.append({"suite":"confirmation_v2" if confirm==2 else "confirmation" if confirm else "primary","seed":seed,
                        "checkpoint":checkpoint,"level":level,"results":results,
                        "new_downstream_acquisition_with_link":bool(f["executed_initial"] and
                            f["downstream_token"] and (not c["downstream_correct"] or
                            f["downstream_work"]["evaluated"] < c["downstream_work"]["evaluated"]))})
            text=state.serialize()
            suite="confirmation_v2" if confirm==2 else "confirmation" if confirm else "primary"
            path=docs/("concept_cycle30_state_"+suite+"_"+str(seed)+".json")
            path.write_text(text)
            restored=ConsolidatingLearner.restore(text)
            checks=all(restored.graph.execute(sid,source.validation[0][0]) ==
                       state.graph.execute(sid,source.validation[0][0])
                       for sid,source in state.graph.sources.items())
            states_saved.append({"suite":suite,"seed":seed,"path":str(path.relative_to(docs.parent)),
                                 "bytes":len(text.encode()),"sha256":hashlib.sha256(text.encode()).hexdigest(),
                                 "restored_sources_verified":checks})
    return {"rows":rows,"states":states_saved,"note":"Both branches attempt downstream promotion. Only the fork may promote the initial task. "
            "A linked new downstream implementation must execute the initial token and beat the control on accuracy or candidate count. "
            "This measures one additional acquisition step and includes promotion costs. No evaluation state is retained."}


if __name__ == "__main__":
    from concept.benchmarks.autoresearch_cycle30 import write
    write("causal_followthrough",run())
