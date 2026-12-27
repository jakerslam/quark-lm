"""Invariant and correctness tests for Quark Concept."""

import unittest

import torch

from concept.architecture.concept_model import (
    BoundConceptModel,
    FactorizedBoundConceptModel,
    FlatConceptModel,
    HierarchicalConceptModel,
)
from concept.environments.logic_spatial import generate_binding_dataset
from concept.environments.objects import generate_object_dataset
from concept.ontology.registry import build_genesis_registry
from concept.ontology.schema import ConceptEntry, RelationshipEdge, RelationType, Rule, SemanticClass, TruthStatus
from concept.operators.geometry_topo import connected_components, has_cycle_directed, sphere_fits_in_box
from concept.operators.logic import detect_contradictions, multi_hop_reachable, query_truth
from concept.operators.sets import ConceptualSetEngine
from concept.representations.binding import hrr_bind, hrr_unbind
from concept.representations.resolution import ResolutionLevel, SemanticResolver


class TestQuarkConcept(unittest.TestCase):
    def test_immutable_uid_survives_address_migration(self) -> None:
        reg = build_genesis_registry()
        uid = "prim:elastic"
        orig = reg.primitives.get(uid).address
        reg.primitives.migrate_address(uid, "9.9.1")
        self.assertEqual(reg.primitives.get(uid).uid, uid)
        self.assertEqual(reg.primitives.get(uid).address, "9.9.1")
        self.assertIsNone(reg.primitives.by_address(orig))
        self.assertEqual(reg.primitives.by_address("9.9.1").uid, uid)

    def test_unknown_distinct_from_false_and_contradiction(self) -> None:
        c = ConceptEntry(
            uid="c:test",
            name="test_obj",
            address="9.1",
            semantic_class=SemanticClass.ENTITY,
            primitive_ids={"prim:sphere"},
            negative_primitive_ids={"prim:rigid"},
        )
        self.assertEqual(query_truth(c, "prim:sphere"), TruthStatus.TRUE)
        self.assertEqual(query_truth(c, "prim:rigid"), TruthStatus.FALSE)
        self.assertEqual(query_truth(c, "prim:orange"), TruthStatus.UNKNOWN)
        self.assertEqual(detect_contradictions(c, {"prim:rigid"}), ["prim:rigid"])

    def test_set_engine_minimal_description_and_fca(self) -> None:
        reg = build_genesis_registry()
        sets = ConceptualSetEngine(reg)
        matches = sets.intersection("prim:sphere", "prim:orange")
        self.assertEqual(matches, {"concept:basketball"})
        minimal, exact = sets.exact_minimal_description("concept:glass_marble")
        self.assertTrue(exact)
        self.assertEqual(sets.intersection(*minimal), {"concept:glass_marble"})
        greedy = sets.greedy_info_gain_description("concept:steel_cube")
        self.assertEqual(sets.intersection(*greedy), {"concept:steel_cube"})

    def test_adaptive_resolution_cycle_safety_and_cache_invalidation(self) -> None:
        reg = build_genesis_registry()
        # Introduce a graph cycle to verify cycle-safe expansion termination
        reg.add_edge(RelationshipEdge("concept:basketball", RelationType.RELATED_TO, "concept:rubber_ball"))
        reg.add_edge(RelationshipEdge("concept:rubber_ball", RelationType.RELATED_TO, "concept:basketball"))
        resolver = SemanticResolver(reg)

        desc_id = resolver.resolve("concept:basketball", level=ResolutionLevel.IDENTITY)
        self.assertEqual(len(desc_id.active_primitives), 0)

        desc_act = resolver.resolve(
            "concept:basketball", level=ResolutionLevel.ACTIVE, query="bounce", context_primitives={"prim:collision"}
        )
        self.assertIn("prim:elastic", desc_act.active_primitives)
        self.assertNotIn("prim:orange", desc_act.active_primitives)
        self.assertIn("prim:rebound_capable", {f.conclusion for f in desc_act.derived_facts})

        desc_exp = resolver.resolve("concept:basketball", level=ResolutionLevel.EXPANDED, max_depth=4)
        self.assertGreater(len(desc_exp.active_primitives), 0)

        # Updating a rule/concept invalidates derivation cache automatically
        v_before = reg.version
        reg.add_rule(Rule("rule:custom_test", "Custom", ("prim:orange",), consequence_primitive="prim:small"))
        self.assertGreater(reg.version, v_before)
        facts_after = reg.derive_for_concept("concept:basketball")
        self.assertIn("prim:small", {f.conclusion for f in facts_after})

    def test_hrr_binding_and_geometry_topo_operators(self) -> None:
        torch.manual_seed(0)
        a = torch.randn(1, 128) / (128**0.5)
        b = torch.randn(1, 128) / (128**0.5)
        rec = hrr_unbind(hrr_bind(a, b), b)
        cos = torch.nn.functional.cosine_similarity(a, rec).item()
        self.assertGreater(cos, 0.5)

        self.assertTrue(sphere_fits_in_box(2.0, (4.0, 5.0, 6.0)))
        self.assertFalse(sphere_fits_in_box(2.5, (4.0, 5.0, 6.0)))
        self.assertEqual(len(connected_components(["a", "b", "c"], [("a", "b")])), 2)
        self.assertTrue(has_cycle_directed(["a", "b"], [("a", "b"), ("b", "a")]))
        self.assertTrue(multi_hop_reachable([("a", "b"), ("b", "c")], "a", "c"))

    def test_environments_ood_isolation_and_neural_gradients(self) -> None:
        obj_ds = generate_object_dataset(n_train=64, n_iid=32, n_ood=32, seed=1)
        tr = [s for s in obj_ds if s.split == "train"]
        ood = [s for s in obj_ds if s.split == "ood"]
        self.assertEqual(len({s.label for s in ood}), 2)
        self.assertTrue(all(s.entity_name.startswith("ZORB_") for s in ood))

        bind_ds = generate_binding_dataset(n_train=32, n_ood=16, seed=2)
        self.assertTrue(any(s.split == "ood" for s in bind_ds))

        reg = build_genesis_registry()
        prims = reg.primitives.all_primitives()
        uid_to_idx = {p.uid: i for i, p in enumerate(prims)}
        m_flat = FlatConceptModel(len(uid_to_idx), 5, dim=32)
        m_hier = HierarchicalConceptModel(reg.primitives, uid_to_idx, 5, dim=32, recur_steps=2)
        m_bound = BoundConceptModel(reg.primitives, uid_to_idx, dim=32, recur_steps=2)

        bp = torch.randint(0, len(uid_to_idx), (4, 6))
        bm = torch.ones((4, 6))
        bq = torch.randint(0, 5, (4,))
        m_flat(bp, bm, bq).sum().backward()
        m_hier(bp, bm, bq).sum().backward()
        self.assertIsNotNone(m_flat.prim_emb.emb.weight.grad)
        self.assertIsNotNone(m_hier.prim_emb.emb.weight.grad)

        sh = torch.randint(0, len(uid_to_idx), (4, 2))
        at = torch.randint(0, len(uid_to_idx), (4, 2, 2))
        mk = torch.ones((4, 2, 2))
        q = torch.randint(0, len(uid_to_idx), (4, 2))
        m_bound(sh, at, mk, q).sum().backward()
        self.assertIsNotNone(m_bound.binder.entity_proj.weight.grad)

        m_fact = FactorizedBoundConceptModel(reg.primitives, uid_to_idx, dim=32)
        logits_f = m_fact(sh, at, mk, q)
        self.assertEqual(logits_f.shape, (4, 2))
        logits_f.sum().backward()
        self.assertIsNotNone(m_fact.role_proj.weight.grad)

    def test_genesis_ii_variable_arity_permutation_and_sparse_graph(self) -> None:
        from concept.architecture.factorized import FactorizedCausalConceptModel, GeneralizedFactorizedConceptModel
        from concept.connectivity.edges import EdgeLifecycle, TypedEdge
        from concept.connectivity.sparse_graph import SparseConceptGraph
        from concept.environments.fortified import generate_fortified_binding
        from concept.ontology.schema import RelationType

        reg = build_genesis_registry()
        prims = reg.primitives.all_primitives()
        uid_to_idx = {p.uid: i for i, p in enumerate(prims)}

        # Fortified generator produces positive targets across multiple entity indices
        ds = generate_fortified_binding(n_entities=4, query_arity=3, n_samples=40, seed=55)
        pos_targets = {s.target_entity_idx for s in ds if s.label == 1}
        self.assertGreater(len(pos_targets), 1)

        # GeneralizedFactorized: variable entity counts & arity + entity permutation invariance
        gf = GeneralizedFactorizedConceptModel(reg.primitives, uid_to_idx, dim=32)
        gf.eval()
        for E in (2, 4, 8, 16):
            for Q in (1, 2, 3, 4):
                ent = torch.randint(0, len(uid_to_idx), (2, E, 4))
                qry = torch.randint(0, len(uid_to_idx), (2, Q))
                with torch.no_grad():
                    out1 = gf(ent, qry)
                    perm = torch.randperm(E)
                    out2 = gf(ent[:, perm, :], qry)
                self.assertEqual(out1.shape, (2, 2))
                self.assertTrue(torch.allclose(out1, out2, atol=1e-5))

        # FactorizedCausal gradient flow
        fc = FactorizedCausalConceptModel(reg.primitives, uid_to_idx, num_queries=5, dim=16)
        fc(torch.randint(0, len(uid_to_idx), (3, 5)), torch.ones(3, 5), torch.randint(0, 5, (3,))).sum().backward()
        self.assertIsNotNone(fc.prim_emb.emb.weight.grad)

        # SparseConceptGraph: actual sparse edge count, gradient flow, prune/reactivate preserves confidence
        edges = [
            TypedEdge(0, 1, RelationType.CAUSES, semantic_confidence=0.99),
            TypedEdge(1, 2, RelationType.ENABLES, semantic_confidence=0.95),
            TypedEdge(2, 3, RelationType.RELATED_TO, semantic_confidence=0.80),
        ]
        g = SparseConceptGraph(num_nodes=4, dim=8, edges=edges)
        nodes = torch.randn(2, 4, 8)
        out = g.propagate_sparse(nodes, max_active_edges=2)
        self.assertEqual(g.last_edges_executed, 2)
        self.assertEqual(g.last_edges_total, 3)
        out.sum().backward()
        self.assertIsNotNone(g.transmission_weight.grad)
        with torch.no_grad():
            g.transmission_weight[2] = 0.0
        pruned = g.prune_below(threshold=0.05)
        self.assertEqual(pruned, 1)
        self.assertEqual(g.edges[2].lifecycle, EdgeLifecycle.PRUNED)
        self.assertEqual(g.edges[2].semantic_confidence, 0.80)
        g.reactivate_all()
        self.assertEqual(g.edges[2].lifecycle, EdgeLifecycle.CANDIDATE)


if __name__ == "__main__":
    unittest.main()
