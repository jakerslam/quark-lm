from itertools import product

from concept.benchmarks.cycle64 import applicability as a


def test_acquisition_and_fail_closed():
    assert a.learn()["rules"] == {"COMP": "rectangle", "CONV": "empty"}
    try:
        a.Screen({"CONV": "symmetric"})
    except ValueError:
        return
    raise AssertionError("uncertified implications must be rejected")


def test_index_covers_exactly_each_factor_and_converse():
    for n in (2, 3):
        paths, factors, masks = a.index(n)
        assert len(paths) == 512
        for f, op in product(factors, ("COMP", "CONV")):
            for i, (label, w, _) in enumerate(paths):
                occurs = any(w[j:j+len(f)] in (f, a.q.flip(f)) for j in range(len(w)))
                assert bool(masks[f, op] >> i & 1) == (label == op and occurs)


def test_extension_closure_on_all_three_node_rectangles():
    nodes = range(3)
    subsets = [[i for i in nodes if mask >> i & 1] for mask in range(8)]
    pairs = list(product(nodes, repeat=2))
    for mask in range(512):
        edges = {p for j, p in enumerate(pairs) if mask >> j & 1}
        for source, target in product(subsets, repeat=2):
            rect = set(product(source, target))
            for ext in (a.join(rect, edges), a.join(edges, rect)):
                assert a.features(ext)["rectangle"]
                assert a.join(ext, ext) <= ext
                assert rect or not ext
