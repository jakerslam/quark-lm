"""Transfer, arithmetic specialization and full-pipeline scaling."""

from pathlib import Path
import sys, random, json, time, statistics, tracemalloc, gzip

DOCS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DOCS / "synthetic" / "cumulative"))
sys.path.append(str(DOCS / "c118"))
from model import load, Model
from state_search import plan
from oracle import apply, satisfied, verdict
from fixtures import act, generate
from intervals import Arithmetic, Composed, specialize
from search import solve, compact, replay, unroll

clock = time.process_time_ns
modes = ("baseline", "release", "direct", "composed", "specialized", "conventional")


def mid_action():
    return dict(
        bounds={"level": [0, 7], "armed": [0, 1], "done": [0, 1]},
        initial={"level": 0, "armed": 0, "done": 0},
        idle={"level": 1},
        deadline=5,
        goal=[["done", "eq", 1]],
        actions=[
            act(
                "reset",
                1,
                [["armed", "eq", 0]],
                [["level", "set", 0], ["armed", "set", 1]],
            ),
            act(
                "pass",
                0,
                [["armed", "eq", 1], ["level", "eq", 2]],
                [["done", "set", 1]],
                earliest=5,
                latest_finish=5,
            ),
        ],
    )


def scaling(horizon, kind):
    return dict(
        bounds={"level": [0, horizon + 2], "reserve": [0, horizon + 2], "done": [0, 1]},
        initial={"level": 0, "reserve": horizon + 2, "done": 0},
        idle={"level": 1, "reserve": -1},
        deadline=horizon + 1,
        goal=[["done", "eq", 1]],
        actions=[
            act(
                "pass",
                1,
                [["level", "ge", horizon], ["reserve", "ge", 2]],
                [["done", "set", 1]],
            ),
            *([act("early noop", 0, [], [])] if kind == "dense" else []),
        ],
    )


def mixed():
    p = scaling(64, "sparse")
    p["bounds"]["prepared"] = [0, 1]
    p["initial"]["prepared"] = 0
    p["actions"] += [
        act(
            "prepare",
            1,
            [["prepared", "eq", 0]],
            [["prepared", "set", 1]],
            earliest=8,
            latest_finish=21,
        )
    ]
    p["actions"][0]["guards"].append(["prepared", "eq", 1])
    p["deadline"] = 66
    return p


def execute(p, mode, lib, special):
    metrics = []
    arith = (
        Composed(lib)
        if mode == "composed"
        else special
        if mode == "specialized"
        else Arithmetic()
    )
    if mode == "baseline":
        r = lib.call("algorithms.guarded_plan", p, 100000)
        if len(r) > 1:
            r = (*r[:2], compact(r[2]), r[3])
    else:
        r, metrics = solve(p, mode, arith, apply, satisfied)
    return r, metrics, getattr(arith, "calls", 0)


def main():
    t = clock()
    lib = load()
    cold = clock() - t
    t = clock()
    dependency = Model(lib.export(["math.difference", "math.ratio"]))
    specialize_model = specialize(dependency)
    setup = clock() - t
    print("load CPU ns", cold, "lookup validation and specialization CPU ns", setup)
    p = mid_action()
    assert verdict(p) == ("optimal", 5)
    r, _, _ = execute(p, "direct", lib, specialize_model)
    assert ("reset", 2, 3) in r[2]
    with gzip.open("raw.jsonl.gz", "wt") as out:
        panel = [("intermediate", 0, p)]
        panel += [
            (f, s, generate(s, f))
            for f in ("transport", "scheduling", "access")
            for s in range(119000, 119032)
        ]
        panel += [("mixed", 64, mixed())]
        panel += [
            (kind, n, scaling(n, kind))
            for n in (16, 64, 256, 1024, 4096, 16384)
            for kind in (["sparse", "dense"] if n <= 1024 else ["sparse"])
        ]
        Path("worlds.jsonl").write_text(
            "".join(json.dumps(row) + "\n" for row in panel)
        )
        for family, seed, p in panel:
            expected = (
                ("optimal", seed + 1)
                if family in ("sparse", "dense") and seed > 256
                else verdict(p)
            )
            assert len(set(p["initial"]) & set(p["idle"])) > 0
            for mode in random.Random(seed).sample(modes, len(modes)):
                samples = []
                for _ in range(3 if family in ("sparse", "dense") else 1):
                    tc, tw = clock(), time.perf_counter_ns()
                    result, m, dispatch = execute(p, mode, lib, specialize_model)
                    verified = clock()
                    if len(result) > 1:
                        replay(p, result, apply, satisfied)
                    finish = clock()
                    samples.append(
                        [verified - tc, finish - verified, time.perf_counter_ns() - tw]
                    )
                if mode == "baseline":
                    checked = plan(p, 100000, m)
                    assert checked[:2] == result[:2]
                assert (
                    result[0],
                    result[1] if len(result) > 1 else None,
                ) == expected, (family, seed, mode, result)
                peak = None
                witness = [0, 0, 0]
                if family in ("sparse", "dense"):
                    tracemalloc.start()
                    rerun, _, _ = execute(p, mode, lib, specialize_model)
                    replay(p, rerun, apply, satisfied)
                    _, peak = tracemalloc.get_traced_memory()
                    tracemalloc.stop()
                    assert rerun == result
                    tick = clock()
                    ticks = unroll(result[2])
                    witness = [
                        len(json.dumps(result[2])),
                        len(json.dumps(ticks)),
                        clock() - tick,
                    ]
                print(
                    json.dumps(
                        [
                            family,
                            seed,
                            mode,
                            result,
                            m,
                            dispatch,
                            samples,
                            peak,
                            witness,
                        ]
                    ),
                    file=out,
                )
    print("108 worlds, 648 arm records")


if __name__ == "__main__":
    main()
