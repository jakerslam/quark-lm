"""Independent graph labels for the shared-destination transfer experiments."""


def transitive(edges):
    return all((i,k) in edges for i,j in edges for h,k in edges if j == h)


def shared(edges):
    return {(i,j) for i,k in edges for j,h in edges if k == h}


def distinct(draw, count, accepts=lambda edges: True, seen=None):
    seen = set() if seen is None else seen
    rows = []
    for _ in range(1000 * count):
        nodes, edges = draw()
        key = frozenset(nodes), frozenset(edges)
        if key not in seen and accepts(edges):
            seen.add(key)
            rows.append((nodes,edges))
            if len(rows) == count:
                return rows
    raise ValueError("insufficient distinct graphs")


def transfer(rng, n, count, seen=None, *, check_square=False):
    """Both classes violate raw transitivity. Only the positive class passes on overlap."""
    nodes = [f"v{i}" for i in range(n)]
    def draw():
        return set(nodes), {(i,j) for i in nodes for j in nodes if i != j and rng.random() < .22}

    def accepts(edges, label):
        if transitive(edges) or all((j,i) in edges for i,j in edges):
            return False
        overlap = shared(edges)
        if transitive(overlap) != label or not any(i!=j for i,j in overlap):
            return False
        if check_square:
            square = {(i,k) for i,j in overlap for h,k in overlap if j==h}
            return transitive(square) == label
        return True

    return tuple(distinct(draw,count,lambda es: accepts(es,label),seen) for label in (True,False))
