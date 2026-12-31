"""Applicability drift and scope revision, with no authority from a ranking score."""

import random, statistics, time

clock = time.process_time_ns


def evaluate(seed, n, epoch, mode):
    rng = random.Random(seed)
    candidates = list(range(n))
    rng.shuffle(candidates)
    preferred = {}
    probes = 0
    hits = 0
    elapsed = clock()
    winners = []
    for i in range(512):
        group = i % 8
        # Stable phase followed by a different valid relationship at each binding.
        world = i // epoch if epoch else 0
        correct = (group + world * 17) % n if i % 23 else None
        first = preferred.get(group) if mode == "feedback" else None
        if first is not None:
            probes += 1
        if first is not None and first == correct:
            hits += 1
            found = first
        else:
            found = None
            for k in candidates:
                if k == first:
                    continue
                probes += 1
                if k == correct:
                    found = k
                    break
        assert found == correct
        if found is not None:
            preferred[group] = found
        winners.append(found)
    return probes, hits, (clock() - elapsed) / 1e6


if __name__ == "__main__":
    for n in (8, 128, 1024):
        for epoch in (0, 64, 1):
            for mode in ("fixed", "feedback"):
                samples = [evaluate(s, n, epoch, mode) for s in range(12)]
                print(
                    n,
                    epoch,
                    mode,
                    *[round(statistics.mean(values), 3) for values in zip(*samples)],
                )
