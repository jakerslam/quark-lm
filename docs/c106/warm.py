"""Persistent exact grounding and matched successor caches on a shared planner."""

import gzip, json, random, time, tracemalloc
from collections import defaultdict
from dataclasses import replace
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f106"))
from activation import Moves, build, reproduce, Activated
from domain import generate, interaction, library_for, compile_case
from domain_oracle import oracle
from planner import Search, Action

MODES = ("cold", "eager", "lifted", "cached", "demand", "accumulated")
clock = time.process_time_ns


class Eager:
    def __init__(self, case, lib):
        moves = Moves(case, lib, "lifted")
        self.index = defaultdict(list)
        for a in moves.partial(None, None, None, None):
            required = dict(a.requires)
            self.index[tuple(required[i] for i in range(4))].append(a)
        self.counts = moves.counts

    def at(self, values):
        return self.index.get(tuple(values[:4]), ())


def change(case, event):
    if event == "width":
        a, *rest = case.edges
        return replace(case, edges=((*a[:3], 1, *a[4:]), *rest))
    if event == "rule":
        return replace(
            case,
            edges=tuple(
                (*a[:3], max(1, a[3] - 1), a[4] + 1, *a[5:]) for a in case.edges
            ),
        )
    return case


def history(seed):
    base = interaction(seed) if seed % 2 == 0 else generate("resource", seed)
    start_load = clock()
    lib = library_for("resource")
    load_cost = clock() - start_load
    for mode in random.Random(seed).sample(MODES, len(MODES)):
        case = base
        prior = None
        fixed = None
        for i in range(192):
            event = {64: "width", 128: "rule"}.get(i, "none")
            case = change(case, event)
            task = replace(
                case,
                horizon=case.horizon + (i % 9 if i >= 32 else 0),
                allowed=tuple(range(len(case.objects)))
                if i >= 96 and i % 3 == 0
                else case.allowed,
            )
            start = clock()
            rebuilding = prior is None or event != "none" or mode == "cold"
            if mode == "cold":
                active, view = build(task, library_for("resource"), "eager")
            else:
                if fixed is None:
                    fixed = compile_case(replace(case, edges=()), lib)
                    fixed_index = Search(fixed, protect=False)
                if prior is None or event != "none":
                    if mode == "eager":
                        view = Eager(case, lib)
                    else:
                        view = Moves(
                            case,
                            lib,
                            {
                                "lifted": "lazy",
                                "cached": "lifted",
                                "demand": "demand",
                                "accumulated": "lifted",
                            }[mode],
                        )
                        if (
                            prior is not None
                            and event == "width"
                            and mode in ("cached", "accumulated")
                        ):
                            source = case.edges[0][1]
                            view.cache = {
                                k: v for k, v in prior.cache.items() if k[1] != source
                            }
                            view.calls = prior.calls.copy()
                    prior = view
                # Reuse nonmovement indexes without rebuilding grounded movement.
                goal = replace(fixed, deadline=task.horizon)
                if task.allowed != case.allowed:
                    goal = compile_case(replace(task, edges=()), lib)
                    active = Activated(goal, view)
                else:
                    active = Activated(replace(goal, actions=()), view)
                    active.problem = goal
                    active.index = fixed_index.index
                    active.unconditional = fixed_index.unconditional
            setup = clock() - start + (load_cost if i == 0 and mode != "cold" else 0)
            before = {} if rebuilding else view.counts.copy()
            tick = clock()
            answer = active.run(10000)
            search = clock() - tick
            tick = clock()
            if answer[0] == "solved":
                assert reproduce(active, task, lib, answer[2]) == answer[1]
            verify = clock() - tick
            truth = oracle(task)
            assert answer[:2] == truth, (seed, mode, i, answer, truth)
            yield [
                seed,
                mode,
                i,
                event,
                answer,
                setup,
                search,
                verify,
                {key: value - before.get(key, 0) for key, value in view.counts.items()},
                len(getattr(view, "cache", getattr(view, "index", {}))),
                active.expansions,
            ]


if __name__ == "__main__":
    with gzip.open("warm.gz", "wt") as out:
        for seed in range(106200, 106210):
            for row in history(seed):
                print(json.dumps(row), file=out)
