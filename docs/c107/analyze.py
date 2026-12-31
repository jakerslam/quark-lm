"""Summarize the six matching controls, physical changes and inverse query."""

from collections import Counter, defaultdict
import gzip, json, statistics as st
from dataclasses import replace
from pathlib import Path
from engine import Binder, Rule
from worlds import fixture, schema
from pack import load
from oracle import solve


def main():
    rows = list(map(json.loads, gzip.open("heldout.gz")))
    assert len(rows) == 744
    cells = defaultdict(list)
    for s, f, m, r in rows:
        cells[f, m].append(r)
    for (f, m), rs in sorted(cells.items()):
        assert len(rs) == 24
        print(
            f,
            m,
            dict(Counter(r["answer"][0] for r in rs)),
            "oracle differences",
            sum(r["answer"][:2] != r["truth"] for r in rs),
            "invalid",
            sum(not r["valid"] for r in rs),
            "mean CPU ms",
            round(st.mean(sum(r["cpu"]) for r in rs) / 1e6, 4),
            "mean evaluated",
            round(st.mean(r["count"].get("evaluated", 0) for r in rs), 2),
            "mean bytes",
            round(st.mean(r["bytes"] for r in rs), 1),
        )
    lib = load()
    inverse = 0
    invalidated = 0
    changes = Counter()
    for seed in range(12700, 12724):
        world = fixture(seed, "coupled")
        satisfying = {
            (p, x)
            for p in (2, 3)
            for x in (4, 5, 6)
            if lib.call("mechanics.balance_at", world.weight, p, world.effort, x)
        }
        assert satisfying == {
            (p, x)
            for p in (2, 3)
            for x in (4, 5, 6)
            if world.weight * p == world.effort * (x - p)
        }
        inverse += bool(satisfying)
        original = rows[
            [
                i
                for i, (s, f, m, a) in enumerate(rows)
                if (s, f, m) == (seed, "coupled", "projected")
            ][0]
        ][3]["answer"]
        edited = replace(world, effort=1 + world.effort % 4)
        changes[original[0], solve(edited)[0]] += 1
        if original[0] == "solved":
            try:
                solve(edited, original[2])
            except (KeyError, AssertionError):
                invalidated += 1
    print("inverse configurations found", inverse, "of 24")
    print("revisions", changes, "invalid old witnesses", invalidated)
    for i, mode, r in map(json.loads, Path("reviewer.jsonl").read_text().splitlines()):
        if mode == "projected":
            print("reviewer", i, r["answer"])
    for rule in [
        Rule("x", (), (("eq", ("slot", 0), 1),), ((1, 1),)),
        Rule("x", (), (("eq", None, 1),), ((1, 1),)),
        Rule("x", (), (("math.add", 1, 1),), ((1, 1),)),
    ]:
        try:
            binder = Binder((rule,), ((None,), (0, 1)), lib, "projected")
            binder.at((None, 0))
        except ValueError:
            pass
        else:
            raise AssertionError("malformed rule accepted")
    print("three malformed rule controls rejected")


if __name__ == "__main__":
    main()
