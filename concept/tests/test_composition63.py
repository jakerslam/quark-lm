from concept.benchmarks.cycle63.composition import run


def test_two_operand_counterfactuals():
    rows = run(63071)["rows"]
    pairs = {r["task"]: r for r in rows if r["arm"] == "pair"}
    for k in (7, "mixed"):
        row = pairs[k]
        assert row["correct"] and len(set(row["operands"])) == 2
        assert all(not m["correct"] for m in row["masks"])
    assert pairs["named"]["correct"]
    assert pairs[5]["correct"] and pairs[5]["masks"][0]["correct"]


def test_opaque_availability():
    from concept.benchmarks.cycle63.transfer import everyday
    first, revised, completed = everyday()["states"]
    assert first["derived"] == [("b", "g"), ("c", "g")]
    assert revised["derived"] == [("b", "f"), ("c", "f")]
    assert revised["unbound_by_inspector"] == ["a"]
    assert not completed["unbound_by_inspector"]
