"""Post-lock matched cold cursor and compilation sensitivity. No milestone credit."""

from lab import *
import statistics as st

seeds = json.load(open("seeds.json"))


def cursor(s, mode):
    bank, episodes, _ = world(s)
    start = clock()
    g = ()
    table = {}
    hist = []
    seen = set()
    recent = {}
    hit = tries = calls = 0
    for t, (x, target) in enumerate(episodes):
        h = table.get(key(x, g))
        pref = ([h] if h != None else []) + [i for i in recent if i != h]
        if mode == "rotate":
            # No assertion that failure in one context invalidates a trial in another.
            tail = it.chain(
                (i for i in range(len(bank)) if i not in seen), range(len(bank))
            )
        else:
            tail = range(len(bank))
        tried = set()
        for i in it.chain(pref, tail):
            if len(tried) == 10:
                break
            if i in tried:
                continue
            tried.add(i)
            if t < 128:
                seen.add(i)
            tries += 1
            y = reference(bank[i])
            calls += len(bank[i])
            if y != target:
                continue
            hit += 1
            if t < 128:
                recent = {i: None, **recent}
                hist.append((x, i))
                if h != None and h != i:
                    g, table = induce(hist)
                else:
                    table[key(x, g)] = i
            break
    size = len(pickle.dumps((g, table, hist, recent, seen)))
    return hit, tries, size, (clock() - start) / 1e6 + 0.01 * tries + 0.001 * calls


for a in ("fixed", "rotate"):
    results = [cursor(s, a) for s in seeds]
    print(a, "solved/192 attempts bytes modeled_ms", list(map(st.mean, zip(*results))))
