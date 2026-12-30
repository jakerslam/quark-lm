"""Cycle 100 ordered links. Reversible packed navigation with implicit source."""

import json, sys, random, time, csv, pickle, tracemalloc
from collections import Counter
from pathlib import Path
from array import array

sys.path.insert(0, str(Path("../c100").resolve()))
from experiment import Graph, fixture

clock = time.process_time_ns


def nat(v):
    assert v >= 0
    b = bytearray()
    while v >= 128:
        b.append(128 | (v & 127))
        v >>= 7
    b.append(v)
    return b


def zz(v):
    return nat(2 * v if v >= 0 else -2 * v - 1)


def read(b, j):
    v = r = 0
    while True:
        a = b[j]
        v |= (a & 127) << r
        j += 1
        if a < 128:
            return v, j
        r += 7


def signed(b, j):
    u, j = read(b, j)
    return (u >> 1) ^ -(u & 1), j


def arrange(nodes, mode, seed):
    ids = list(range(8, len(nodes)))
    if mode == "permuted":
        random.Random(seed).shuffle(ids)
    if mode == "popular":
        freq = Counter(v for p in nodes[8:] for v in p)
        ids.sort(key=lambda i: -freq[i])
    if mode == "family":
        ids.sort(key=lambda i: nodes[i])
    inv = list(range(8)) + ids
    loc = [0] * len(nodes)
    for i, a in enumerate(inv):
        loc[a] = i
    return loc, [None] * 8 + [(loc[nodes[a][0]], loc[nodes[a][1]]) for a in ids]


def pack(nodes, roots, kind):
    b = bytearray()
    idx = array("I")
    width = (len(nodes).bit_length() + 7) // 8
    patterns = []
    if kind == "motif":
        patterns = [
            k
            for k, n in Counter(
                i - a for i in range(8, len(nodes)) for a in nodes[i]
            ).most_common(127)
        ]
        table = {k: j for j, k in enumerate(patterns)}
    for s in range(8, len(nodes)):
        if kind != "fixed":
            idx.append(len(b))
        for t in nodes[s]:
            if kind == "fixed":
                b.extend(t.to_bytes(width, "little"))
            elif kind == "id":
                b.extend(nat(t))
            elif kind == "gap":
                b.extend(nat(s - t))
            elif kind == "relative":
                b.extend(zz(s - t))
            elif kind == "xy":
                b.extend(zz(t % 64 - s % 64))
                b.extend(zz(t // 64 - s // 64))
            elif kind == "local":
                if s >> 7 == t >> 7:
                    b.append(t & 127)
                else:
                    b.append(128)
                    b.extend(nat(t))
            elif kind == "mixed":
                b.extend(
                    nat(
                        min(2 * t, 2 * ((s - t) * 2 if s >= t else 2 * (t - s) - 1) + 1)
                    )
                )
            elif kind == "motif":
                h = table.get(s - t, 127)
                b.append(h)
                if h == 127:
                    b.extend(nat(t))
            elif kind == "sparse":
                diff = [(t // k) % 64 - (s // k) % 64 for k in (1, 64, 4096)]
                b.append(sum((v != 0) << i for i, v in enumerate(diff)))
                for v in diff:
                    if v:
                        b.extend(zz(v))
            else:
                raise ValueError(kind)
    return kind, width, bytes(b), idx, patterns, array("I", roots)


def children(blob, s):
    kind, w, b, idx, pat, roots = blob
    if kind == "fixed":
        j = (s - 8) * 2 * w
        return int.from_bytes(b[j : j + w], "little"), int.from_bytes(
            b[j + w : j + 2 * w], "little"
        )
    j = idx[s - 8]
    out = []
    for _ in range(2):
        if kind in ("id", "gap", "mixed"):
            t, j = read(b, j)
            if kind == "gap":
                t = s - t
            if kind == "mixed":
                t = s - ((t >> 2) ^ -((t >> 1) & 1)) if t & 1 else t >> 1
        elif kind == "relative":
            v, j = signed(b, j)
            t = s - v
        elif kind == "xy":
            x, j = signed(b, j)
            y, j = signed(b, j)
            t = s + x + 64 * y
        elif kind in ("local", "motif"):
            a = b[j]
            j += 1
            if kind == "motif" and a < 127:
                t = s - pat[a]
            elif kind == "local" and a < 128:
                t = (s & ~127) + a
            else:
                t, j = read(b, j)
        elif kind == "sparse":
            mask = b[j]
            j += 1
            t = s
            for i in range(3):
                if mask >> i & 1:
                    v, j = signed(b, j)
                    t += v * 64**i
        out.append(t)
    return tuple(out)


def audit(seed, n):
    t = clock()
    g = Graph()
    roots = [g.encode(p) for p in fixture(seed, n, False)[0]]
    cpu = clock() - t
    raw = [(i, j) for i, p in enumerate(g.nodes) if p for j in p]
    ref = next(
        row
        for row in csv.DictReader(open("prior/address-audit.csv"))
        if int(row["seed"]) == seed and int(row["roots"]) == n
    )
    for col, fn in [
        ("absolute_u7", lambda i, j: len(nat(j))),
        ("gap_u7", lambda i, j: len(nat(i - j))),
        (
            "delta_xy_64_s7",
            lambda i, j: len(zz(j % 64 - i % 64)) + len(zz(i // 64 - j // 64)),
        ),
    ]:
        assert int(ref[col]) == sum(fn(i, j) for i, j in raw), (
            seed,
            col,
            ref[col],
            sum(fn(i, j) for i, j in raw),
            len(raw),
        )
    if seed not in seeds[:4]:
        return
    for mode in ("ingest", "permuted", "popular", "family"):
        t = clock()
        loc, nodes = arrange(g.nodes, mode, seed)
        r = [loc[i] for i in roots]
        layout = clock() - t
        for k in [
            "fixed",
            "id",
            "relative",
            "xy",
            "local",
            "mixed",
            "motif",
            "sparse",
        ] + (["gap"] if mode == "ingest" else []):
            t = clock()
            blob = pack(nodes, r, k)
            packed = clock() - t
            t = clock()
            snap = pickle.dumps(blob)
            save = clock() - t
            t = clock()
            for i, p in enumerate(nodes[8:], 8):
                assert children(blob, i) == p
            decode = clock() - t
            t = clock()
            total = 0
            for h in blob[-1][:1000]:
                stack = [h]
                while stack:
                    v = stack.pop()
                    if v < 8:
                        total += v
                    else:
                        stack.extend(children(blob, v))
            nav = clock() - t
            if k == "fixed" and mode == "ingest":
                baseline = total
            assert total == baseline
            print(
                json.dumps(
                    dict(
                        seed=seed,
                        n=n,
                        mode=mode,
                        codec=k,
                        links=len(raw),
                        linkbytes=len(blob[2]),
                        snapshot=len(snap),
                        resident=sum(sys.getsizeof(v) for v in blob)
                        + sys.getsizeof(blob)
                        + sum(map(sys.getsizeof, blob[4])),
                        source=cpu,
                        layout=layout,
                        pack=packed,
                        save=save,
                        decode=decode,
                        nav=nav,
                        life=cpu + layout + packed + save + nav,
                    )
                ),
                flush=True,
            )


if __name__ == "__main__":
    seeds = json.load(open("../c100/seeds.json"))
    for s in seeds:
        audit(s, 10000)
    audit(seeds[0], 100000)
    print("25 fixtures matched", file=sys.stderr)
