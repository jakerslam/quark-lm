"""Exact-time heap and conservative release jump controls."""

from collections import defaultdict
from heapq import heappop, heappush
from itertools import count
from statistics import median
import time, json, tracemalloc
from random import Random
from run import load, request
from state_search import plan
from fixtures import act
from oracle import apply, idle_tick, satisfied, replay


def conventional(p, stats, jump=False):
    idle = p["idle"]
    release = min(
        (a.get("earliest", 0) for a in p["actions"] if a.get("enabled", True) is True),
        default=0,
    )
    invariant = all(not idle.get(k, 0) for k, _, _ in p["goal"])
    initial = tuple(sorted(p["initial"].items()))
    queue = [(0, 0, initial)]
    ordinal = count(1)
    back = {(0, initial): None}
    stats.update(expanded=0, generated=0, frontier=1)

    def add(t, state, parent, step):
        key = t, tuple(sorted(state.items()))
        stats["generated"] += 1
        if key not in back:
            back[key] = parent, step
            heappush(queue, (t, next(ordinal), key[1]))

    while queue:
        t, _, vector = heappop(queue)
        state = dict(vector)
        key = t, vector
        if satisfied(state, p["goal"]):
            runs = []
            cursor = key
            while back[cursor] is not None:
                cursor, step = back[cursor]
                runs.append(step)
            events = []
            for name, start, end in reversed(runs):
                if name == "$idle":
                    events.extend((name, sec, sec + 1) for sec in range(start, end))
                else:
                    events.append((name, start, end))
            return ("optimal", t, events, vector)
        stats["expanded"] += 1
        # No enabled action can start before the minimum release. A goal
        # independent of idle deltas cannot become true along this wait.
        step = (release - t) if jump and invariant and t < release else 1
        if t + step <= p["deadline"]:
            next_state = (
                {k: v + step * idle.get(k, 0) for k, v in state.items()}
                if step > 1
                else idle_tick(p, state)
            )
            # Constant signed deltas stay within each box between valid endpoints.
            if next_state is not None and all(
                lo <= next_state[k] <= hi for k, (lo, hi) in p["bounds"].items()
            ):
                add(t + step, next_state, key, ("$idle", t, t + step))
        for a in p["actions"]:
            successor = apply(p, state, a, t, False)
            if successor is not None:
                nxt, end = successor
                add(end, nxt, key, (a["id"], t, end))
        stats["frontier"] = max(stats["frontier"], len(queue))
    return ("infeasible",)


def world(release, kind):
    p = dict(
        bounds={"fuel": [0, release + 2], "done": [0, 1]},
        initial={"fuel": release + 2, "done": 0},
        idle={"fuel": -1},
        goal=[["done", "eq", 1]],
        deadline=release + 1,
        actions=[
            act(
                "run",
                1,
                [["fuel", "ge", 2]],
                [["done", "set", 1], ["fuel", "add", -2]],
                earliest=release,
            )
        ],
    )
    if kind == "mixed":
        p["actions"].append(act("early noop", 0, [], []))
    return p


def main():
    lib = load()
    with open("scaling.jsonl", "w") as out:
        for horizon, kind in (
            (64, "release"),
            (512, "release"),
            (2048, "release"),
            (512, "mixed"),
        ):
            p = world(horizon, kind)

            def run(mode):
                stats = {}
                if mode == "integrated":
                    result = lib.solve(request(p), trace=False)["values"]["solution"]
                else:
                    result = conventional(p, stats, jump=mode == "event")
                assert tuple(result[:2]) == ("optimal", horizon + 1)
                replay(p, result)
                return result, stats

            for mode in Random(horizon).sample(
                ["integrated", "conventional", "event"], 3
            ):
                samples = []
                for i in range(5):
                    start, wall = time.process_time_ns(), time.perf_counter_ns()
                    result, stats = run(mode)
                    samples.append(
                        (time.process_time_ns() - start, time.perf_counter_ns() - wall)
                    )
                tracemalloc.start()
                other, _ = run(mode)
                retained, peak = tracemalloc.get_traced_memory()
                tracemalloc.stop()
                assert result == other
                if mode == "integrated":
                    trace = []
                    plan(p, 10000, trace)
                    stats = trace[0]
                payload = len(json.dumps(result))
                print(
                    json.dumps(
                        [horizon, kind, mode, stats, samples, retained, peak, payload]
                    ),
                    file=out,
                )
                print(
                    horizon,
                    kind,
                    mode,
                    stats,
                    round(median(s[0] for s in samples) / 1e6, 3),
                    round(peak / 1024, 1),
                    payload,
                )


if __name__ == "__main__":
    main()
