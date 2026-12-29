import pytest
from concept.benchmarks.astra62.integrity import (
    Learner,
    POS,
    NEG,
    numeric,
    revision,
    relational,
    seed,
)
from concept.benchmarks.astra62.pressure import task, probe


def test_authority():
    x = numeric()
    for key in (
        "cached",
        "trusted_after_archival",
        "replacement",
        "direct_mutation",
        "default_unverified",
        "direct_ledger_write",
        "reregister",
        "after_revision",
    ):
        assert "untrusted_token" in x[key], key
    assert x["late_ledger_has_token"] and x["inflight"] == "36"
    assert revision()["withdraw_evidence"]["independent"] == "invalidated"
    assert relational()["unscoped_revision"] == "validated"


def test_scope_and_independent_validation():
    lr = Learner(incremental=True)
    req = dict(pos_graphs=[POS], neg_graphs=[NEG], scope="one")
    for rows in [[], [(*NEG, True)]]:
        assert (
            lr.resolve(dict(req, validation_graphs=rows))["status"]
            == "failed_verification"
        )
        assert not lr.graph.lib.tokens
    tid = lr.resolve(req)["token_id"]
    lr = Learner.restore(lr.serialize())
    assert (
        lr.resolve(dict(counterexample_graphs=[NEG], scope="two"))["status"]
        == "no_contradiction"
    )
    assert lr.graph.lib.authorized(tid)
    lr.resolve(dict(counterexample_graphs=[NEG], scope="one"))
    assert not lr.graph.lib.authorized(tid)


@pytest.mark.parametrize("s", range(63071, 63076))
def test_repeated_restart(s):
    a, root = seed()
    b = Learner.restore(a.serialize())
    for k in (2, 4, 8, 16):
        for _ in range(3):
            b = Learner.restore(b.serialize())
        x, y = [probe(learner, task(s, k), f"q{k}") for learner in (a, b)]
        assert x == y and x["valid"]
        assert a.dep_ledger.to_dict() == b.dep_ledger.to_dict()
    for learner in (a, b):
        ledger = learner.dep_ledger
        ledger.record_logical_support([x["tid"]], "dependent")
        ledger.record_logical_support([root], "alt")
        ledger.record_logical_support(["other"], "alt")
        ledger.revise_on_contradiction(root)
        assert (
            ledger.items["dependent"] == "invalidated"
            and ledger.items["alt"] == "valid"
        )
        ledger.add_independent_evidence("dependent", "measurement")
        assert ledger.items["dependent"] == "valid"
        assert (
            Learner.restore(learner.serialize()).dep_ledger.to_dict()
            == ledger.to_dict()
        )


def test_partial_restore():
    lr, root = seed()
    del lr.dep_ledger.items[root]
    with pytest.raises(ValueError, match="missing_relational_authority"):
        Learner.restore(lr.serialize())


def test_validation_partition_and_scope_restore():
    lr = Learner(incremental=True)
    req = dict(pos_graphs=[POS], neg_graphs=[NEG], scope="x")
    assert (
        lr.resolve(dict(req, validation_graphs=[(*POS, True)]))["status"]
        == "failed_verification"
    )
    assert not lr.graph.lib.tokens
    assert (
        lr.resolve(dict(req, validation_graphs=[(set("ab"), set(), False)]))["status"]
        == "failed_verification"
    )
    assert not lr.graph.lib.tokens
    tid = lr.resolve(dict(req, validation_graphs=[(set("ab"), set(), True)]))[
        "token_id"
    ]
    del lr.dep_ledger.scopes[tid]
    with pytest.raises(ValueError, match="inconsistent_relational_identity"):
        Learner.restore(lr.serialize())
    lr.dep_ledger = None
    with pytest.raises(ValueError, match="missing_relational_ledger"):
        Learner.restore(lr.serialize())
