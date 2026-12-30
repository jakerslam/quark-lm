"""Only the benchmark runner sees the laws. Symbol maps take external -> internal."""

from itertools import pairwise, product

DX = (1, 0, -1, 0)


def robot(w):
    h = x = 0
    for a in w:
        if a == "0":
            x += DX[h]
        else:
            h = (h + (1 if a == "1" else -1)) % 4
    return x


def jobs(w):
    prev = best = 0
    for a in w:
        prev, best = best, max(best, prev + 1 + int(a))
    return best


def store(w):
    n = 0
    for a in w:
        n = min(3, n + 1) if a == "0" else max(0, n - 1) if a == "1" else 0
    return n


def pairs(w):
    n = count = 0
    for a in w:
        if a == "0":
            n += 1
        elif a == "1":
            count += n
    return count


def calc(w):
    x = 0
    for a in w:
        x = x + 1 if a == "0" else 2 * x if a == "1" else -x
    return x


def queue(w, limit=None):
    n = done = 0
    for a in w:
        if a == "0" and n != limit:
            n += 1
        elif a == "1" and n:
            done += 1
            n -= 1
    return done


DOMAINS = {
    "robot": robot,
    "jobs": jobs,
    "store": store,
    "pairs": pairs,
    "calc": calc,
    "queue": queue,
}


def check(name, w):
    # Alternative references on short words.
    if name == "robot":
        pos = 0
        heading = 1
        for a in w:
            if a == "0":
                pos += heading
            else:
                heading *= 1j if a == "1" else -1j
        return int(pos.real)
    if name == "jobs":
        return max(
            sum((1 + int(x)) * k for x, k in zip(w, m))
            for m in product((0, 1), repeat=len(w))
            if not any(x and y for x, y in pairwise(m))
        )
    if name == "store":
        t = [(1, 0, 0), (2, 0, 0), (3, 1, 0), (3, 2, 0)]
        i = 0
        for x in w:
            i = t[i][int(x)]
        return i
    if name == "pairs":
        return sum(w[:i].count("0") for i, c in enumerate(w) if c == "1")
    if name == "calc":
        return sum(
            (-1) ** w[i + 1 :].count("2") * 2 ** w[i + 1 :].count("1")
            for i, c in enumerate(w)
            if c == "0"
        )
    waiting = []
    served = []
    for i, c in enumerate(w):
        if c == "0":
            waiting.append(i)
        elif c == "1" and waiting:
            served.append(waiting.pop(0))
    return len(served)
