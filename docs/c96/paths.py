"""Public planning stress test. Each popped endpoint pays independent validation."""

import heapq, random


def search(seed, mode):
    rng = random.Random(seed)
    # cheap corridor, expensive shortcut, invalid attracting sink
    n = rng.randrange(10, 25)
    edges = {i: [(1, i + 1)] for i in range(n)}
    edges[0] += [(4, n + 1), (1, -1)]
    edges[-1] = [(1, -1)]
    edges[n + 1] = [(1, n)]
    q = [(0, 0, 0)]
    closed = set()
    while q:
        _, g, k = heapq.heappop(q)
        if k in closed:
            continue
        closed.add(k)
        if k == n:
            return g, len(closed)
        for c, v in edges[k]:
            if v in closed:
                continue
            h = 0 if v == n else 1
            score = dict(
                ucs=g + c, astar=g + c + h, local=c / (0.99 if v == -1 else 0.5), beam=c
            )[mode]
            heapq.heappush(q, (score, g + c, v))
        if mode == "beam":
            q = heapq.nsmallest(1, q)
    return None, len(closed)


if __name__ == "__main__":
    for s in range(32):
        print(s, *[search(s, m) for m in ("local", "ucs", "astar", "beam")])
