"""Joint maximization. No domain logic in learned_plan."""

from itertools import product

from domains import DX, jobs, robot


def learned_plan(masks, left, right, keep=(True, True)):
    assert left["gain"] == right["gain"] == [1, 1, 1]
    t, u = left["table"], right["table"]
    layer = {(): (left["start"] + right["start"], "", 0, 0)}
    peak = 1
    trials = 0
    for mask in masks:
        out = {}
        for val, w, s, r in layer.values():
            for a in mask:
                j = int(a)
                ns, d = t[s][j]
                nr, e = u[r][j]
                key = (ns if keep[0] else 0, nr if keep[1] else 0)
                v = val + d + e
                if key not in out or out[key][0] < v:
                    out[key] = v, w + a, ns, nr
                trials += 1
        layer = out
        peak = max(peak, len(layer))
    val, w, _, _ = max(layer.values())
    return val, w, peak, trials


def direct_plan(masks, heading, job):
    # Optimize over action and whether to accept the current job simultaneously.
    layer = {(0, 0): (0, "")}
    peak = 1
    trials = 0
    for mask in masks:
        out = {}
        for (h, prev), (val, w) in layer.items():
            for a in mask:
                move = heading[a]
                nh = (h + {"0": 0, "1": 1, "2": -1}[move]) % 4
                nv = val + (DX[h] if move == "0" else 0)
                for selected in range(2 - prev):
                    k = (nh, selected)
                    v = nv + selected * (1 + int(job[a]))
                    if k not in out or v > out[k][0]:
                        out[k] = v, w + a
                    trials += 1
        layer = out
        peak = max(peak, len(layer))
    return *max(layer.values()), peak, trials


def actual(w, h, j):
    return robot("".join(map(h.get, w))) + jobs("".join(map(j.get, w)))


def brute(masks, h, j):
    return max(actual("".join(w), h, j) for w in product(*masks))
