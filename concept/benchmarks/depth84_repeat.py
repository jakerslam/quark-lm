"""A conventional repeat-until-stable tactic, applied to one learned record."""

import json
from unittest.mock import patch
from concept.benchmarks.depth84_double import build, d

native = d.solve


def repeat(p, g, arm, records):
    if not records:
        return native(p, g, "bounded", records)
    ops = tuple(records[0]["ops"])
    cur = p
    seen = {p}
    seq = ()
    for _ in range(20):
        nxt, _ = d.rel.apply_strategy_seq(cur, ops)
        if nxt in seen:
            break
        seen.add(nxt)
        seq += ops
        cur = nxt
    proof, _ = d.rel.derive_with_strategy_seq(p, g, seq, max_steps=64)
    return list(seq), proof, 1


def run():
    results = []
    with patch.object(d, "solve", repeat):
        for seed in range(8401, 8406):
            for mirror in (False, True):
                lr = d._make_learner()
                for n in (1, 2, 4, 8, 16):
                    lr, a = d.request(
                        lr, build(seed, n, False, mirror), "repeat", n == 1
                    )
                    _, b = d.request(lr, build(seed, n, True, mirror), "repeat", False)
                    results.append(
                        dict(seed=seed, mirror=mirror, n=n, train=a, transfer=b)
                    )
    (d.OUT / "repeat.json").write_text(json.dumps(results))


if __name__ == "__main__":
    run()
