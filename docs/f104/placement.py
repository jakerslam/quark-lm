"""Append-only online placement on existing DAG, absolute XY versus local displacements."""

from address import *
from substrate import PRIM_FWD_TABLES


def trial(nodes, roots, seed, mode):
    t = clock()
    sites = {}
    position = []
    tested = 0
    links = {}
    recent = {}
    for i, child in enumerate(nodes):
        if not child or mode == "serial":
            x, y = i % 128, i // 128
        else:
            a, b = child
            if mode == "recent":
                a = recent.get(a, a)
            x, y = position[a]
            if mode == "both":
                x = (x + position[b][0]) // 2
                y = (y + position[b][1]) // 2
            if mode == "random":
                x, y = (i * 7919 % 65536) % 256, (i * 7919 % 65536) // 256
        # bounded probe then an unused overflow row
        for dx, dy in [
            (0, 0),
            (1, 0),
            (0, 1),
            (-1, 0),
            (0, -1),
            (2, 0),
            (0, 2),
            (-2, 0),
            (0, -2),
        ]:
            p = (x + dx, y + dy)
            tested += 1
            if p not in sites:
                break
        else:
            p = (i, 1000000)
        sites[p] = i
        position.append(p)
        if child:
            for a in child:
                recent[a] = i
            links[p] = tuple(
                (position[a][0] - p[0], position[a][1] - p[1]) for a in child
            )
    allocate = clock() - t
    t = clock()
    size = len(pickle.dumps((position, links, roots)))
    save = clock() - t
    count = sum(len(zz(x)) + len(zz(y)) for pair in links.values() for x, y in pair)
    t = clock()
    tr = []
    for root in roots[:1000]:
        stack = [position[root]]
        leaves = []
        while stack:
            p = stack.pop()
            if p in links:
                for dx, dy in reversed(links[p]):
                    stack.append((p[0] + dx, p[1] + dy))
            else:
                leaves.append(sites[p])
        tr.append(leaves)
    nav = clock() - t
    return dict(
        seed=seed,
        mode=mode,
        allocate=allocate,
        tested=tested,
        bytes_per_link=count / (2 * len(links)),
        save=save,
        size=size,
        nav=nav,
        life=allocate + save + nav,
    ), tr


if __name__ == "__main__":
    for s in json.load(open("../c100/seeds.json"))[:4]:
        g = Graph()
        ps = fixture(s, 10000, False)[0]
        roots = [g.encode(p) for p in ps]
        for a in ("serial", "random", "first", "both", "recent"):
            row, tr = trial(g.nodes, roots, s, a)
            assert [tuple(p) for p in tr] == ps[:1000]
            print(json.dumps(row))
