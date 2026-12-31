"""Adversarial transport beyond the observed carrier. Failed transfers are kept."""

import json, random
from collections import Counter
from acquire import OPS, invoke
from analysis import rows


def targets(seed):
    rng = random.Random(seed)
    word = []
    for g in range(1, 5):
        word.extend(
            (rng.randrange(3), rng.randrange(3)) if g == 1 else (rng.randrange(3),)
        )
        yield tuple(word)
        # Keep the target RNG stream aligned with held-out relabeling in acquire.
        for _ in range(24):
            ids = rng.sample(range(11), 11)
            rng.shuffle(ids)


def run():
    results = Counter()
    retained = {}
    with open("transfer.jsonl", "w") as out:
        for seed, mode, g, synthesis, *_ in rows("acquire.jsonl"):
            if mode != "macro":
                continue
            learned = retained.setdefault(seed, [(i,) for i in range(len(OPS))])
            expansion = tuple(token for i in synthesis for token in learned[i])
            learned.append(expansion)
            target = list(targets(seed))[g - 1]
            for carrier in (11, 13, 17, 19):
                ops = [
                    tuple((x + 1) % carrier for x in range(carrier)),
                    tuple((2 * x) % carrier for x in range(carrier)),
                    tuple(1 if x == 0 else 0 if x == 1 else x for x in range(carrier)),
                ]
                disagreement = [
                    x
                    for x in range(carrier)
                    if invoke(expansion, x, ops) != invoke(target, x, ops)
                ]
                if carrier == 11:
                    assert not disagreement
                results[carrier, not disagreement] += 1
                print(
                    json.dumps([seed, g, carrier, expansion, target, disagreement]),
                    file=out,
                )
    print(sorted(results.items()))


if __name__ == "__main__":
    run()
