"""Independent warmup cost and portable-state audit."""
import time
from concept.benchmarks.cycle30_tasks import workloads
from concept.tokens.autonomous_reasoner import AutonomousReasoner
from concept.tokens.constructive_reasoner import ConsolidatingLearner


def run():
    rows=[]
    for seed in (3001,3002,3003,3101,3102,3103,3201,3202,3203):
        t=time.perf_counter()
        state=AutonomousReasoner()
        for i,task in enumerate(workloads()[0]):
            d,h=task.samples(seed*1000+i)
            state.experience(task.name,d,h,task.names)
        state.factor()
        from concept.tokens.structural_families import discover_families
        family_start=time.perf_counter()
        families=discover_families(state.graph)
        state.metrics["family_primitive_ops"]=families["costs"]["primitive_ops"]
        state.metrics["family_calls"]=families["costs"]["calls"]
        state.refresh()
        family_seconds=time.perf_counter()-family_start
        elapsed=time.perf_counter()-t
        learner=ConsolidatingLearner(state.graph)
        restored=ConsolidatingLearner.restore(learner.serialize())
        checks=[restored.graph.execute(sid,{"x":11}) == learner.graph.execute(sid,{"x":11})
                for sid in learner.graph.sources]
        rows.append({"seed":seed,"elapsed_seconds":elapsed,"state":state.snapshot(),
                     "portable_bytes":len(learner.serialize().encode()),"families":families,"family_seconds":family_seconds,
                     "restore_verified":all(checks),"source_checks":len(checks)})
    return {"rows":rows,"note":"Common Cycle 29 warmup costs are charged to B, D and E in the tournament. "
            "This separate replay measures primitive/candidate counts; wall times vary between runs."}


if __name__ == "__main__":
    from concept.benchmarks.autoresearch_cycle30 import write
    write("warmup_accounting",run())
