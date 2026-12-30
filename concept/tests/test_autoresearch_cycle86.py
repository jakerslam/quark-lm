from concept.benchmarks.cycle86_reference import G, _make_learner, task
from concept.benchmarks.autoresearch_cycle79 import _add_rel
from concept.tokens import relations as r


def test_interleaving_retains_native_prefix_service_and_budget():
    premise = task(8401, 3, False)
    for budget in (0, 1, 5, 16):
        native = r.discover_strategy_guided(
            premise, G, max_states=budget, guidance_mode="native"
        )
        guided = r.discover_strategy_guided(
            premise,
            G,
            max_states=budget,
            guidance_mode="interleaved",
            reserved_native=2,
        )
        assert guided["found"] == native["found"]
        assert guided["proof_attempts"] <= budget
        assert guided["states_popped"] <= budget
        if guided["found"]:
            assert r.verify_proof(premise, G, guided["steps"])[0]


def test_cost_trigger_retains_scoped_observations_and_respects_revocation():
    learner = _make_learner()
    for i in range(1, 6):
        _add_rel(learner, str(i), task(8401, i, False), "test")
    req = dict(
        mode="select_applicable",
        scope="test",
        nodes={0, 1},
        target_edges={(0, 0)},
        target_var="R",
        env={},
        auto_discover_on_cost=True,
        reflective_mode="learned",
        discovery_cost_threshold=1,
        max_internal_prover_calls=24,
        promote_discovered_goals=True,
    )
    passive = learner.resolve(dict(req, discovery_cost_threshold=10**9))
    assert "discovery" not in passive
    assert not learner.dep_ledger.reflective_observations
    active = learner.resolve(req)
    assert active["auto_discovery_triggered"]
    assert active["discovery"]["internal_prover_calls"] <= 24
    assert learner.dep_ledger.reflective_observations["test"]
    saved = learner.restore(learner.serialize())
    assert (
        saved.dep_ledger.reflective_observations
        == learner.dep_ledger.reflective_observations
    )
    saved.dep_ledger.revise_on_contradiction("1")
    result = saved.resolve(dict(req, auto_discover_on_cost=False))
    assert "1" not in result["applicable"]
    metadata = saved.dep_ledger.to_dict()
    rows = metadata["reflective_observations"]["test"]
    rows.extend([["bad", {"op": "SUBSET"}, {}, True], ["bad", {}, {}, "true"]])
    assert (
        r.DependencyLedger.from_dict(metadata).reflective_observations
        == saved.dep_ledger.reflective_observations
    )
