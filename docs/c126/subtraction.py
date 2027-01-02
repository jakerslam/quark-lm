"""Compare the locked redundant circuit proof against the retained recipe."""

import json
from pathlib import Path
from random import Random
import subprocess

from capabilities import RUNTIME, Model, answer, cases, catalog, load, solve, timer


def locked_pack(path):
    relative=Path("docs/synthetic/cumulative")/path
    return json.loads(subprocess.check_output(
        ["git","show",f"f2df823:{relative}"],cwd=RUNTIME,text=True))


def main():
    current=load()
    old=Model([r for r in current.export() if not r["id"].startswith("electrical.")]
              +locked_pack("packs/electrical.json"))
    variants={"dual":(old,catalog(old,locked_pack("roles.json"))),
              "single":(current,catalog(current))}
    inputs=[(q,expected) for seed in range(96) for q,expected in cases(seed)
            if q["objective"].startswith("mixed.")]
    for seed in (0,1):
        for q,_ in list(cases(seed))[:3]:
            for tweak in ("remove","invalid"):
                task=dict(q,facts=[dict(f) for f in q["facts"] if tweak!="remove" or f["role"]!="mixed.r3"])
                if tweak=="invalid":
                    for fact in task["facts"]:
                        if fact["role"]=="mixed.r3":
                            fact["value"]=0
                assert {solve(model,task,registry)["status"] for model,registry in variants.values()} == {
                    "unknown" if tweak=="remove" else "blocked"
                }
    durations={name:[] for name in variants}
    order=list(variants)
    rng=Random(126)
    for _ in range(7):
        rng.shuffle(order)
        for name in order:
            model,registry=variants[name]
            results,cpu=timer(lambda:[solve(model,q,registry) for q,_ in inputs])
            assert all(answer(r,q["objective"])==want for r,(q,want) in zip(results,inputs))
            durations[name].append(cpu)
    print(json.dumps(dict(requests=len(inputs),matched_trials_cpu_ns=durations,
                          missing_and_invalid_controls="passed")))


if __name__=="__main__":
    main()
