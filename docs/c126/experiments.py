"""Matched route experiments for verified bounds, learning, and discovery."""

from argparse import ArgumentParser
import gzip
import json
from pathlib import Path
from random import Random
import time
import tracemalloc

from pathways import Limits, Preference, Policy, investigate, load, make_policy, qualification, solve

HERE = Path(__file__).resolve().parent
ARMS = (
    ("direct","none"), ("fixed","local"), ("fixed","relaxed"),
    ("uniform","none"), ("uniform","local"), ("uniform","relaxed"),
    ("last","relaxed"), ("eps05","relaxed"), ("eps20","relaxed"), ("novel","relaxed"),
)
REGIMES = ("improve","equal","switch","crowded","fresh","rotated")


def instance(rng, i, regime):
    # Each arm uses a real directed path and distinct side topology. Shared
    # route identities and requirements come from the task, not learned affinity.
    n = 24 if regime == "crowded" else 5
    old_active = regime != "switch" or i < 48 or i >= 96
    new_active = i >= 48 and (regime != "switch" or i < 96)
    edges, arms = [], []
    for k in range(n):
        if k == 1 and not new_active:
            continue
        length = 2 if k == 1 and regime != "equal" else 4
        branch = []
        for j in range(length):
            src = "s" if not j else f"a{k}.{j}"
            dst = "g" if j == length-1 else f"a{k}.{j+1}"
            energy = 1 if k in (0,1) or j == 0 else 7 + (j+k)%3
            width = 3 if k != 0 or old_active else 1
            branch.append([f"road{k}.{j}",src,dst,1,energy,width])
        # Different side graphs are real failed search work when the host
        # executes the arm. They cannot connect to the target.
        width = (4 if k in (0,1) and regime == "equal" else
                 2 if k == 1 else 10 + (k%9))
        for j in range(width):
            parent = "s" if j == 0 else f"spur{k}.{(j-1)//2}"
            branch.append([f"tail{k}.{j}",parent,f"spur{k}.{j}",rng.randint(0,2),1+j%2,3])
        # The equal case gives the incumbent and newcomer the same structure and costs.
        if regime == "equal" and k == 0:
            branch = branch[:4] + [row for row in branch[4:8]]
        edges.extend(branch)
        key = f"arm{k}"
        if regime == "rotated" and i >= 48 and k in (0,1):
            key = f"arm{1-k}"
        arms.append(dict(key=key,ids=[row[0] for row in branch]))
    ctx = "new" if regime == "fresh" and i >= 48 else "same"
    return dict(family="route",context=ctx,arms=arms, problem=dict(
        edges=edges,source="s",target="g",budget=7,deadline=10,width=2))


def clock():
    return time.process_time_ns(), time.perf_counter_ns()


def elapsed(start):
    now=clock()
    return [now[i]-start[i] for i in (0,1)]


def play(model, kind, mode, seed, data, measure=True):
    start=clock()
    policy = make_policy(kind,seed)
    init=elapsed(start)
    requests=[]
    for request in data:
        start=clock()
        adjusted, rejected=qualification(request,mode)
        qualification_ns=elapsed(start)
        start=clock()
        if isinstance(policy,Preference):
            policy.begin()
        result=solve(model,adjusted,policy,Limits(attempts=8,calls=12))
        work_ns=elapsed(start)
        witness=result["witness"]
        arm=result["witness"][3][0] if witness and witness[3] else None
        requests.append(dict(status=result["status"], witness_edge=arm,
                             elapsed=witness[1] if witness else None, stats=result["stats"],
                             rejected=len(rejected), screening_ns=qualification_ns,
                             work_ns=work_ns, explore=getattr(policy,"explorations",0),
                             incumbent=policy.history.get(request["context"],{}).get("winner")))
    start=clock()
    blob=policy.portable()
    export=elapsed(start)
    start=clock()
    restored=(Preference if isinstance(policy,Preference) else Policy).restore(blob)
    restore=elapsed(start)
    assert restored.portable()==blob
    # Restored preference is compared on a fresh request, including exploration RNG.
    # This audit is outside the timed lifecycle and is deterministic.
    if measure:
        last=data[-1]
        assert investigate(model,last,policy,mode,trace=True)==investigate(model,last,restored,mode,trace=True)
    return dict(rows=requests,init=init,export=export,restore=restore,
                preference_bytes=len(json.dumps(restored.history,separators=(",",":"))),
                portable_bytes=len(blob),
                lifecycle_ns=[init[i]+export[i]+restore[i]+sum(
                    r["screening_ns"][i]+r["work_ns"][i] for r in requests) for i in (0,1)])


def run(seeds, output):
    begin=clock()
    model=load()
    canonical_load=elapsed(begin)
    with gzip.open(output,"wt") as stream:
        print(json.dumps(dict(canonical_load=canonical_load)),file=stream)
        for index, seed in enumerate(seeds):
            for regime in REGIMES:
                network=Random(seed)
                begin=clock()
                data=[instance(network,i,regime) for i in range(128)]
                generation=elapsed(begin)
                pairs=list(ARMS)
                Random(seed+len(regime)).shuffle(pairs)
                for kind, mode in pairs:
                    results=play(model,kind,mode,seed,data)
                    if index==0 and regime in ("improve","crowded"):
                        tracemalloc.start()
                        shadow=play(model,kind,mode,seed,data,measure=False)
                        assert len(shadow["rows"])==128
                        results["memory"]=tracemalloc.get_traced_memory()
                        tracemalloc.stop()
                    print(json.dumps(dict(seed=seed,regime=regime,kind=kind,mode=mode,
                                          generation_ns=generation,**results),separators=(",",":")),file=stream)


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--seeds",type=Path)
    args=parser.parse_args()
    run(json.loads(args.seeds.read_text()) if args.seeds else [11,29],args.output)
