from concept.benchmarks.compounding72 import audit, corpus, run
from concept.benchmarks.compounding72_summary import summarize


def test_unfamiliar_curricula_and_checkpoint_budget():
    graphs,sets,held = corpus()
    items = [item for k,v in sets.items() if k!="nested" for item in v]
    assert len({frozenset(frozenset(e) for n,e in pos) for pos,_,_ in items}) == 36
    waves,lr = run(graphs,sets["1"],"recursive")
    audit(waves,lr,held["1"])
    assert all(t["audit"] for w in waves for t in w["new"])
    assert summarize([{"waves":waves}],0)["acquired"] == 0
    assert summarize([{"waves":waves}],waves[0]["cumulative_ms"])["acquired"] == 2


def test_same_wave_composition_is_not_recursive_depth():
    entries = [{"ancestry":[(1,"a"),(1,"b"),(2,"c")]},
               {"ancestry":[(1,"a"),(2,"b"),(3,"c")]}]
    row = {"cumulative_ms":10,"new":[],"awards":entries}
    result = summarize([{"waves":[row]}],10)
    assert result["deep"] == 1 and result["cross"] == 2
