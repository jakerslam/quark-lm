"""Coupled constraints, revision economics and compact transient action records."""

from warm import *
from activation import Moves
import activation
from collections import Counter
from dataclasses import dataclass
import gc
import copy
from library import Library


@dataclass(frozen=True, slots=True)
class Compact:
    name: str
    requires: tuple
    writes: tuple
    duration: int
    earliest: int
    latest: int | None


def integrated():
    outcomes = Counter()
    lib = library_for("resource")
    for seed in range(106300, 106332):
        case = interaction(seed)
        for axis in (
            "full",
            "no-turn",
            "no-refill",
            "no-inspection",
            "no-window",
            "no-fuel",
            "wide",
        ):
            modified = case
            if axis == "no-inspection":
                modified = replace(case, inspect=False)
            if axis == "no-window":
                modified = replace(
                    case, edges=tuple((*e[:6], 0, None) for e in case.edges)
                )
            if axis == "no-fuel":
                modified = replace(
                    case, fuel=0, edges=tuple((*e[:5], 0, *e[6:]) for e in case.edges)
                )
            if axis == "wide":
                modified = replace(
                    case, edges=tuple((*e[:3], 8, *e[4:]) for e in case.edges)
                )
            p = compile_case(
                modified, lib, rotate=axis != "no-turn", refill=axis != "no-refill"
            )
            r = Search(p).run(10000)
            assert r[:2] == oracle(
                modified, rotate=axis != "no-turn", refill=axis != "no-refill"
            )
            outcomes[axis, r[0], r[1]] += 1
    print("integration", sorted(outcomes.items()))


def revision():
    lib = library_for("resource")
    with open("revision.jsonl", "w") as out:
        for seed in range(106400, 106448):
            case = generate("resource", seed)
            old, stored = build(case, lib, "lifted")
            old.run(10000)
            for event in ("width", "rule", "object", "time", "fuel", "definition"):
                revised = change(case, event)
                solve_case = revised
                active_lib = lib
                if event == "object":
                    revised = replace(case, objects=((1, 1), *case.objects[1:]))
                if event == "time":
                    revised = replace(case, horizon=case.horizon - 3)
                if event == "fuel":
                    revised = replace(case, fuel=case.fuel + 1)
                if event == "definition":
                    # Replace width comparison globally by a stricter comparison.
                    # Raw-fact equivalent on the tested inputs is width minus one.
                    revised = replace(
                        case,
                        edges=tuple((*e[:3], e[3] - 1, *e[4:]) for e in case.edges),
                    )
                    records = copy.deepcopy(list(lib.records.values()))
                    law = next(r for r in records if r["id"] == "spatial.fit")
                    law["body"] = [
                        "kernel",
                        "le",
                        ["call", "spatial.width", ["arg", 0], ["arg", 1], ["arg", 2]],
                        ["kernel", "sub", ["arg", 3], ["literal", 1]],
                    ]
                    law["dependencies"] = ["spatial.width"]
                    law["evidence"] = [[[2, 3, 0, 2], False], [[2, 3, 0, 3], True]]
                    active_lib = Library()
                    revalidate = clock()
                    active_lib.import_records(records)
                    revalidate = clock() - revalidate
                    solve_case = case
                else:
                    solve_case = revised
                    revalidate = 0
                truth = oracle(revised)
                for retain in (False, True):
                    start = clock()
                    q, view = build(solve_case, active_lib, "lifted")
                    if retain and event in ("width", "object", "time"):
                        first = case.edges[0][1]
                        view.cache = {
                            k: v
                            for k, v in stored.cache.items()
                            if not (
                                event == "width"
                                and k[1] == first
                                or event == "object"
                                and k[0] == 0
                            )
                        }
                        view.calls = stored.calls.copy()
                    transferred = len(view.cache)
                    prepared = clock()
                    r = q.run(10000)
                    done = clock()
                    assert r[:2] == truth
                    if r[0] == "solved":
                        assert reproduce(q, solve_case, active_lib, r[2]) == r[1]
                    print(
                        json.dumps(
                            [
                                seed,
                                event,
                                retain,
                                len(stored.cache),
                                transferred,
                                view.counts["candidate_bindings"],
                                prepared - start + revalidate,
                                done - prepared,
                                clock() - done,
                                r,
                            ]
                        ),
                        file=out,
                    )


def materialization():
    lib = library_for("resource")
    with open("alloc.jsonl", "w") as out:
        for seed in range(106500, 106524):
            case = generate("resource", seed)
            truth = oracle(case)
            for factory in random.Random(seed).sample([Action, Compact], 2):
                activation.Action = factory
                before = sum(s["collections"] for s in gc.get_stats())
                start = clock()
                for _ in range(3):
                    q, view = build(case, lib, "demand")
                    r = q.run(10000)
                    assert r[:2] == truth
                time_ns = clock() - start
                collections = sum(s["collections"] for s in gc.get_stats()) - before
                if r[0] == "solved":
                    assert reproduce(q, case, lib, r[2]) == r[1]
                tracemalloc.start()
                probe, _ = build(case, lib, "demand")
                assert probe.run(10000)[:2] == truth
                retained, peak = tracemalloc.get_traced_memory()
                tracemalloc.stop()
                print(
                    json.dumps(
                        [
                            seed,
                            factory.__name__,
                            time_ns // 3,
                            retained,
                            peak,
                            collections,
                            view.counts["constructed"],
                            q.expansions,
                        ]
                    ),
                    file=out,
                )
    activation.Action = Action


if __name__ == "__main__":
    integrated()
    revision()
    materialization()
