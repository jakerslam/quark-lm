from concept.benchmarks.audit66 import economics as e, selection as s, everyday
from concept.benchmarks.audit66.balanced import balanced


def test_equal_candidate_decisions():
    for words,graphs,labels in [balanced(5, 66789),e.batch(5, "planted", 66801)]:
        expected = [w for w in words if all(e.oracle(w,g)==v for g,v in zip(graphs,labels))]
        for arm in ("primitive","first","any"):
            assert e.evaluate(words,graphs,labels,arm)[0] == expected


def test_requirement_chaining():
    (empty,core,_,target,_), links = s.acquire()
    reduced = [pair for pair in links if pair != (empty,target)]
    assert {empty,core} <= s.requirements(target,reduced)
    assert empty not in s.requirements(target,[(p,q) for p,q in reduced if core not in (p,q)])


def test_everyday_restore():
    data = everyday.run()
    for k in ("rental","swaps"):
        assert data[k]["correct"] == data[k]["checked"] > 0
    assert data["rental"]["example"] == "60"
    assert data["swaps"]["example"] is False
