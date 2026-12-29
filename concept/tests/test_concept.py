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

    def test_genesis_iii_constructive_balance_and_masking(self) -> None:
        from concept.architecture.factorized import VALID_AGGREGATORS, GeneralizedFactorizedConceptModel
        from concept.environments.fortified import EXTENDED_ROLES, compute_dataset_stats, exact_binding_oracle, generate_fortified_binding

        reg = build_genesis_registry()
        prims = reg.primitives.all_primitives()
        uid_to_idx = {p.uid: i for i, p in enumerate(prims)}

        # Constructive 50/50 balance even at E=16 and E=128
        for n_ent in (2, 16, 128):
            ds, stats = generate_fortified_binding(n_entities=n_ent, query_arity=2, n_samples=40, seed=7 + n_ent, return_stats=True)
            self.assertEqual(stats["pos_ratio"], 0.5)
            self.assertEqual(stats["unique_samples"], len(ds))
            for s in ds:
                self.assertEqual(exact_binding_oracle(s.entities, s.query_prims), s.label)

        # Extended 8-role arity stress generation
        ds8, st8 = generate_fortified_binding(n_entities=4, query_arity=8, n_samples=20, seed=99, roles=EXTENDED_ROLES, return_stats=True)
        self.assertEqual(st8["pos_ratio"], 0.5)
        self.assertTrue(all(exact_binding_oracle(s.entities, s.query_prims) == s.label for s in ds8))

        # Entity mask, prop mask, query mask, empty query, negated predicate
        for agg in VALID_AGGREGATORS:
            m = GeneralizedFactorizedConceptModel(reg.primitives, uid_to_idx, dim=16, aggregator=agg)
            m.eval()
            ent = torch.randint(0, len(uid_to_idx), (2, 4, 4))
            qry = torch.randint(0, len(uid_to_idx), (2, 3))
            q_mask = torch.tensor([[1, 1, 0], [0, 0, 0]], dtype=torch.float32)  # row 1 is empty query
            e_mask = torch.tensor([[1, 1, 0, 0], [1, 1, 1, 1]], dtype=torch.float32)
            p_mask = torch.ones((2, 4, 4), dtype=torch.float32)
            p_mask[0, 0, 3] = 0.0
            with torch.no_grad():
                logits = m(ent, qry, query_mask=q_mask, entity_mask=e_mask, prop_mask=p_mask)
            self.assertEqual(logits.shape, (2, 2))
            self.assertEqual(logits[1].argmax(-1).item(), 0)  # empty query returns False

    def test_genesis_iii_rules_contextual_sparse_and_unified(self) -> None:
        from concept.architecture.rule_slots import DifferentiableRuleSlots, rule_recovery_metrics
        from concept.architecture.unified import UnifiedQuarkConceptModel
        from concept.connectivity.contextual_graph import ContextualSparseGraph, degree_matched_random_edges
        from concept.connectivity.edges import TypedEdge
        from concept.environments.causal_world import build_procedural_causal_world, check_rule_identifiability
        from concept.environments.multihop import LABEL_UNPROVABLE, generate_multihop_dataset
        from concept.ontology.schema import RelationType

        reg = build_genesis_registry()
        prims = reg.primitives.all_primitives()
        uid_to_idx = {p.uid: i for i, p in enumerate(prims)}
        idx_to_uid = [p.uid for p in prims]

        # Identifiable procedural causal world + rule slot extraction & gradients
        world = build_procedural_causal_world(0)
        ident = check_rule_identifiability(world)
        self.assertTrue(all(v["identifiable"] for v in ident.values()))

        rs = DifferentiableRuleSlots(len(uid_to_idx), len(world.rules), num_clauses=2, mode="dnf")
        out = rs(torch.randint(0, len(uid_to_idx), (4, 6)), torch.ones(4, 6), torch.randint(0, len(world.rules), (4,)))
        (out.sum() + 0.01 * rs.sparsity_loss()).backward()
        self.assertIsNotNone(rs.tri_logits.grad)
        ext = rs.extract_rules(idx_to_uid, threshold=0.5)
        rm = rule_recovery_metrics(ext, {qid: list(r.clauses) for qid, r in enumerate(world.rules)})
        self.assertIn("f1", rm)

        # Vectorized vs loop oracle exact numerical equivalence
        edges = [
            TypedEdge(0, 2, RelationType.CAUSES),
            TypedEdge(1, 2, RelationType.ENABLES),
            TypedEdge(2, 3, RelationType.CAUSES),
            TypedEdge(3, 4, RelationType.RELATED_TO),
        ]
        deg_rand = degree_matched_random_edges(edges, 6, seed=3)
        self.assertEqual(len(deg_rand), len(edges))

        g = ContextualSparseGraph(6, 8, edges, context_dim=4)
        x = torch.randn(3, 6, 8)
        with torch.no_grad():
            y_loop = g.propagate_loop_oracle(x)
            y_vec = g.propagate_vectorized(x)
        self.assertTrue(torch.allclose(y_loop, y_vec, atol=1e-5))

        y_ctx, gates = g.propagate_contextual(x, torch.randn(3, 4), top_k=2, straight_through=True)
        self.assertEqual(gates.shape, (3, len(edges)))
        y_ctx.sum().backward()
        self.assertIsNotNone(g.edge_key_emb.grad)

        # Multihop distinguishes UNPROVABLE from FALSE
        mh = generate_multihop_dataset(n_samples=30, min_depth=1, max_depth=3, seed=5)
        self.assertIn(LABEL_UNPROVABLE, {s.label for s in mh})

        # Unified model executes end-to-end with zero Core transformer dependency
        u = UnifiedQuarkConceptModel(reg.primitives, uid_to_idx, len(world.rules), edges, num_nodes=6, dim=16)
        self.assertGreater(u.parameter_breakdown()["total"], 0)
        b_out = u.forward_binding(torch.randint(0, len(uid_to_idx), (2, 3, 4)), torch.randint(0, len(uid_to_idx), (2, 2)))
        r_out = u.forward_rules(torch.randint(0, len(uid_to_idx), (2, 6)), torch.ones(2, 6), torch.zeros(2, dtype=torch.long))
        x_u = torch.randn(3, 6, 16)
        p_out, _, hops = u.forward_propagate(x_u, torch.zeros(3, dtype=torch.long), top_k=2)
        self.assertEqual(b_out.shape, (2, 2))
        self.assertEqual(r_out.shape, (2, 2))
        self.assertEqual(p_out.shape, (3, 6, 16))
        self.assertEqual(u.graph.last_edges_executed, 2)
        self.assertGreaterEqual(hops, 1)

    def test_genesis_iii_1_genuine_sparse_hook_and_integrated(self) -> None:
        from concept.architecture.integrated_concept import IntegratedQuarkConcept
        from concept.connectivity.edges import TypedEdge
        from concept.connectivity.sparse_exec import GenuineSparseGraph
        from concept.environments.integrated_scene import exact_integrated_oracle, generate_integrated_dataset
        from concept.environments.rule_families import (
            build_rule_families,
            enumerate_binary_domain,
            functional_equivalence,
        )
        from concept.ontology.schema import RelationType

        # 1. Forward-hook proof that ONLY selected 10 edges per example execute (100 total!)
        edges = [TypedEdge(i % 20, (i + 1) % 20, RelationType.CAUSES if i % 2 == 0 else RelationType.ENABLES) for i in range(100)]
        g = GenuineSparseGraph(20, 8, edges, context_dim=8)
        hook_vecs = [0]
        handles = [op.register_forward_hook(lambda _m, inp, _o: hook_vecs.__setitem__(0, hook_vecs[0] + inp[0].shape[0])) for op in g.rel_ops]
        x = torch.randn(3, 20, 8)
        q = torch.randn(3, 8)
        g.eval()
        with torch.no_grad():
            y_sp, counters = g.forward_sparse(x, q, top_k=10)
        for h in handles:
            h.remove()
        with torch.no_grad():
            y_ref = g.forward_masked_dense_ref(x, q, top_k=10)
        self.assertEqual(hook_vecs[0], 30)  # 3 examples * 10 edges, NOT 300!
        self.assertEqual(counters.executed_batch_edge_pairs, 30)
        self.assertTrue(torch.allclose(y_sp, y_ref, atol=1e-5))

        # 2. Functional rule equivalence across full 2^6=64 domain
        domain = enumerate_binary_domain(6)
        r_xor = [r for r in build_rule_families() if r.name == "xor_AB"][0]
        eq = functional_equivalence(r_xor.eval_vec, lambda v: int(v[0] != v[1]), domain)
        self.assertTrue(eq["exact_functional_equiv"])
        self.assertEqual(eq["counterexamples"], 0)

        # 3. Integrated scene oracle & single-loss gradient flow through ALL modules
        ds = generate_integrated_dataset(4, 20, seed=7)
        self.assertTrue(all(exact_integrated_oracle(s.entities, s.edges) == s.label for s in ds))
        reg = build_genesis_registry()
        prims = reg.primitives.all_primitives()
        uid_to_idx = {p.uid: i for i, p in enumerate(prims)}
        m = IntegratedQuarkConcept(reg.primitives, uid_to_idx, dim=16)
        logits, state = m(
            torch.randint(0, len(uid_to_idx), (2, 4, 4)),
            torch.tensor([[0, 1], [1, 2]]),
            torch.tensor([[1, 2], [2, 3]]),
            torch.tensor([[0, 1], [0, 1]]),
            torch.ones(2, 2),
        )
        logits.sum().backward()
        self.assertIsNotNone(m.prim_emb.emb.weight.grad)
        self.assertIsNotNone(m.bind_proj.weight.grad)
        self.assertIsNotNone(m.query_vec.grad)
        self.assertIsNotNone(m.rel_key.weight.grad)
        self.assertIsNotNone(m.rule_net[0].weight.grad)
        self.assertEqual(state.total_edges, 4)

    def test_autoresearch_cycle2_counterfactual_no_shortcuts(self) -> None:
        from collections import Counter
        from concept.environments.integrated_scene_v2 import generate_counterfactual_integrated_dataset
        from concept.ontology.schema import RelationType

        ds = generate_counterfactual_integrated_dataset(20, seed=7)
        pos = [s for s in ds if s.label == 1]
        neg = [s for s in ds if s.label == 0]
        self.assertEqual(len(pos), 20)
        self.assertEqual(len(neg), 20)
        # Exact identical global primitive & relation-type multisets across pos and neg
        self.assertEqual(
            Counter(r for s in pos for _, _, r in s.edges),
            Counter(r for s in neg for _, _, r in s.edges),
        )
        self.assertEqual(
            Counter(p for s in pos for e in s.entities for p in e),
            Counter(p for s in neg for e in s.entities for p in e),
        )
        self.assertTrue(all(len(s.edges) == 4 for s in ds))
        self.assertTrue(all(sum(r == RelationType.CAUSES for _, _, r in s.edges) == 1 for s in ds))

    def test_autoresearch_cycle3_quark_nano_and_visual_transfer(self) -> None:
        from concept.architecture.nano import PersistentRule, QuarkNano, verify_proof
        from concept.ontology.schema import TruthStatus
        from concept.visual.scene_renderer import deterministic_cv_extract, generate_nested_containment_scenes

        reg = build_genesis_registry()
        prims = reg.primitives.all_primitives()
        uid_to_idx = {p.uid: i for i, p in enumerate(prims)}

        nano = QuarkNano(reg.primitives, uid_to_idx, dim=4)
        self.assertEqual(nano.resource_report()["trainable_neural_params"], 234)
        nano.register_rule(PersistentRule("r1", "a_to_b", frozenset({"a"}), consequence="b"))
        nano.register_rule(PersistentRule("r2", "b_to_c", frozenset({"b"}), consequence="c"))

        # TRUE with verifiable proof, UNKNOWN abstention, and DISPUTED detection
        r_true = nano.query_deduce({"a"}, "c")
        self.assertEqual(r_true.status, TruthStatus.TRUE)
        self.assertTrue(verify_proof({"a"}, r_true.proof, nano.rules, "c"))
        self.assertEqual(nano.query_deduce({"a"}, "missing").status, TruthStatus.UNKNOWN)
        self.assertEqual(nano.query_deduce({"a"}, "c", negated_facts={"c"}).status, TruthStatus.DISPUTED)

        # Exception revision does not break unblocked case
        nano.revise_rule_add_exception("r1", "blocked")
        self.assertEqual(nano.query_deduce({"a"}, "c").status, TruthStatus.TRUE)
        self.assertEqual(nano.query_deduce({"a", "blocked"}, "c").status, TruthStatus.UNKNOWN)

        # Visual grounding: pixels -> CV extractor -> frozen QuarkNano transitive containment
        sc = generate_nested_containment_scenes(1, seed=11)[0]
        objs, rels = deterministic_cv_extract(sc.image)
        self.assertEqual(len(objs), 3)
        by_c = {o.color: o.obj_id for o in objs}
        rv = nano.query_transitive_relation(rels, "contains", by_c[sc.objects[0].color], by_c[sc.objects[2].color])
        self.assertEqual(rv.status, TruthStatus.TRUE)

    def test_autoresearch_cycle4_autonomous_induce_save_reload_compose(self) -> None:
        import itertools, tempfile
        from pathlib import Path
        from concept.architecture.nano import Observation, QuarkNano, verify_proof
        from concept.ontology.schema import TruthStatus

        reg = build_genesis_registry()
        uid_to_idx = {p.uid: i for i, p in enumerate(reg.primitives.all_primitives())}
        nano = QuarkNano(reg.primitives, uid_to_idx, dim=4)

        # Acquire two hidden local rules from observations only (NO manual register_rule!)
        for bits in itertools.product((0, 1), repeat=2):
            pos = frozenset(name for name, b in zip(("A", "B"), bits) if b == 1)
            nano.observe(Observation(f"c{bits}", pos, outcome_name="C", outcome_value=int("A" in pos and "B" in pos)))
        for bits in itertools.product((0, 1), repeat=2):
            pos = frozenset(name for name, b in zip(("C", "D"), bits) if b == 1)
            nano.observe(Observation(f"e{bits}", pos, outcome_name="E", outcome_value=int("C" in pos and "D" in pos)))
        nano.induce_rule("C", ["A", "B"], max_clauses=1, steps=400, lr=0.12, seed=1337)
        nano.induce_rule("E", ["C", "D"], max_clauses=1, steps=400, lr=0.12, seed=1337)

        # Save to disk and reload into a BRAND-NEW QuarkNano instance
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "nano_c4.pt"
            size = nano.save_state(p)
            self.assertGreater(size, 0)
            reloaded = QuarkNano.load_state(p, reg.primitives)

        r = reloaded.query_deduce({"A", "B", "D"}, "E", max_steps=8)
        self.assertEqual(r.status, TruthStatus.TRUE)
        self.assertTrue(verify_proof({"A", "B", "D"}, r.proof, reloaded.rules, "E"))
        self.assertEqual(reloaded.query_deduce({"A", "D"}, "E", max_steps=8).status, TruthStatus.UNKNOWN)

    def test_autoresearch_cycle5_indexed_engine_and_macros(self) -> None:
        from concept.architecture.indexed_engine import IndexedRuleEngine
        from concept.architecture.nano import PersistentRule

        eng = IndexedRuleEngine()
        for j in range(100):
            eng.add_rule(PersistentRule(f"d{j}", f"d{j}", frozenset({f"x{j}"}), consequence=f"y{j}"))
        eng.add_rule(PersistentRule("r1", "a_to_b", frozenset({"A"}), consequence="B"))
        eng.add_rule(PersistentRule("r2", "bz_to_w", frozenset({"B", "Z"}), consequence="W"))

        rs = eng.query_full_scan({"A", "Z"}, "W")
        ri = eng.query_indexed({"A", "Z"}, "W")
        self.assertEqual(rs.status, "true")
        self.assertEqual(ri.status, "true")
        self.assertLess(ri.counters.rules_retrieved, rs.counters.rules_retrieved)

        # Distinct epistemic & budget outcomes
        self.assertEqual(eng.query_indexed({"A"}, "missing").status, "unknown")
        self.assertEqual(eng.query_indexed({"A"}, "missing", negated_facts={"missing"}).status, "false")
        self.assertEqual(eng.query_indexed({"A", "Z"}, "W", negated_facts={"W"}).status, "disputed")
        self.assertEqual(eng.query_indexed({"A", "Z"}, "W", max_evals=1).status, "budget_exhausted")

        # Macro consolidation + automatic dependency invalidation on rule removal
        m = eng.consolidate_two_step_macro("r1", "r2", "macro_AB_W")
        self.assertIsNotNone(m)
        self.assertIn("macro_AB_W", eng.rules)
        eng.remove_rule("r1")
        self.assertNotIn("macro_AB_W", eng.rules)
        self.assertEqual(eng.query_indexed({"A", "Z"}, "W").status, "unknown")

    def test_autoresearch_cycle6_arc_procedural_synthesis(self) -> None:
        from concept.benchmarks.intelligence.arc_procedural import (
            PRIMITIVE_OPS,
            generate_arc_procedural_tasks,
            solve_program_bfs,
        )

        tasks = generate_arc_procedural_tasks(seed=42)
        t_1op = [t for t in tasks if t.split == "1op"][0]
        t_3op = [t for t in tasks if t.split == "3op_ood"][0]
        pred1, prog1, _ = solve_program_bfs(t_1op, PRIMITIVE_OPS, max_depth=2, max_evals=100)
        self.assertEqual(pred1, t_1op.test_out)
        self.assertEqual(len(prog1), 1)
        pred3, prog3, _ = solve_program_bfs(t_3op, PRIMITIVE_OPS, max_depth=3, max_evals=700)
        self.assertEqual(pred3, t_3op.test_out)
        self.assertIsNotNone(prog3)

    def test_autoresearch_cycle7_semantic_codec_and_ceiling(self) -> None:
        from concept.architecture.nano import QuarkNano
        from concept.benchmarks.intelligence.arc_ceiling import generate_ceiling_tasks
        from concept.codec.semantic_codec import parse_query_en, parse_rule_en, render_result_en, render_rule_en
        from concept.ontology.schema import TruthStatus

        reg = build_genesis_registry()
        uid_to_idx = {p.uid: i for i, p in enumerate(reg.primitives.all_primitives())}
        nano = QuarkNano(reg.primitives, uid_to_idx, dim=4)

        r1 = parse_rule_en("If A and B then C.", "r1")
        r2 = parse_rule_en("If C and not G then D.", "r2")
        self.assertIsNotNone(r1)
        self.assertIsNotNone(r2)
        self.assertEqual(render_rule_en(r1), "If A and B then C.")
        nano.register_rule(r1)
        nano.register_rule(r2)

        q = parse_query_en("Is D true?")
        self.assertEqual(q, "D")
        self.assertIn("Yes, D is true", render_result_en(q, nano.query_deduce({"A", "B"}, q)))
        self.assertIn("Unknown", render_result_en(q, nano.query_deduce({"A", "B", "G"}, q)))
        self.assertIn("Disputed", render_result_en(q, nano.query_deduce({"A", "B"}, q, negated_facts={"D"})))

        ceiling_tasks = generate_ceiling_tasks(seed=77)
        self.assertEqual(len({t.level for t in ceiling_tasks}), 6)

    def test_autoresearch_cycle8_cognitive_primitives_and_codec_v1(self) -> None:
        from concept.benchmarks.intelligence.arc_ceiling import generate_ceiling_tasks
        from concept.benchmarks.intelligence.arc_procedural import PRIMITIVE_OPS
        from concept.benchmarks.intelligence.cognitive_dsl import solve_cognitive_staged
        from concept.codec.semantic_codec_v1 import parse_relation_v1, parse_rule_v1, render_rule_en_v1

        base_lib = {n: (f, 1) for n, f in PRIMITIVE_OPS.items()}
        tasks = generate_ceiling_tasks(seed=77)
        t_l4 = [t for t in tasks if t.level == 4][0]
        t_l5 = [t for t in tasks if t.level == 5][0]
        p4, ast4, c4 = solve_cognitive_staged(t_l4.demos, t_l4.test_in, base_lib, colors=(1, 2, 3))
        self.assertEqual(p4, t_l4.test_out)
        self.assertIn("APPLY(", ast4)
        self.assertGreater(c4.primitive_ops_executed, 0)

        p5, ast5, _ = solve_cognitive_staged(t_l5.demos, t_l5.test_in, base_lib, colors=(1, 2, 3))
        self.assertEqual(p5, t_l5.test_out)
        self.assertIn("IF(", ast5)

        # Semantic Codec V1: exceptions, paraphrase inversion, explicit UNSUPPORTED
        r = parse_rule_v1("If elastic and collision then rebound unless frozen.", "r_exc")
        self.assertIsNotNone(r)
        self.assertEqual(render_rule_en_v1(r), "If collision and elastic then rebound unless frozen.")
        self.assertEqual(parse_relation_v1("BoxA contains BoxB."), parse_relation_v1("BoxB is inside BoxA."))
        self.assertIsNone(parse_rule_v1("Not a valid rule sentence.", "bad"))

    def test_autoresearch_cycle9_selective_library_and_codec_v2(self) -> None:
        from concept.benchmarks.intelligence.arc_ceiling import generate_ceiling_tasks
        from concept.benchmarks.intelligence.arc_procedural import PRIMITIVE_OPS, _compose
        from concept.benchmarks.intelligence.selective_library import (
            OperatorDescriptor,
            SelectiveOperatorLibrary,
            build_base_descriptors,
        )
        from concept.codec.semantic_codec_v2 import parse_rule_bilingual, render_result_bilingual
        from concept.architecture.nano import QuarkNano

        # 1. Selective activation restores L3 even with 500 distractor operators stored!
        lib = SelectiveOperatorLibrary(build_base_descriptors())
        for j in range(500):
            lib.add(OperatorDescriptor(f"d:{j}", f"D_{j}", j % 2 == 0, True, is_primitive=False, expanded_depth=2, fn=lambda g: g))
        tasks = generate_ceiling_tasks(seed=77)
        for t in [x for x in tasks if x.level == 3]:
            pred, _, _, meta = lib.solve_adaptive(t.demos, t.test_in, max_depth=3, max_evals=700)
            self.assertEqual(pred, t.test_out)
            self.assertEqual(meta["active_ops"], 8)

        # 2. Semantic Codec V2: EN == ES canonical equivalence & zero untranslated English in ES
        r_en, st_en = parse_rule_bilingual("If elastic and collision then rebound unless frozen.", "r1", "en")
        r_es, st_es = parse_rule_bilingual("Si elástico y colisión entonces rebote a menos que congelado.", "r1", "es")
        self.assertEqual((st_en, st_es), ("ok", "ok"))
        self.assertEqual(r_en.pos_preconditions, r_es.pos_preconditions)
        self.assertEqual(r_en.exception_conditions, r_es.exception_conditions)
        self.assertEqual(r_en.consequence, r_es.consequence)
        self.assertEqual(parse_rule_bilingual("If elastic or rigid then rebound.", "b", "en")[1], "unsupported")
        self.assertEqual(parse_rule_bilingual("If plasma then rebound.", "b", "en")[1], "unknown_vocab")

        reg = build_genesis_registry()
        nano = QuarkNano(reg.primitives, {p.uid: i for i, p in enumerate(reg.primitives.all_primitives())}, dim=4)
        nano.register_rule(r_es)
        es_txt = render_result_bilingual("motion.rebound", nano.query_deduce({"mat.elastic", "state.collision"}, "motion.rebound"), "es")
        self.assertIn("rebote", es_txt)
        self.assertNotIn("rebound", es_txt)

    def test_autoresearch_cycle10_concept_token_network(self) -> None:
        from concept.tokens.conceptual_token import ConceptToken, ConceptTokenNetwork, HyperRuleNode

        net = ConceptTokenNetwork()
        net.register_token(ConceptToken("mat.elastic", "material", {"en": "elastic", "es": "elástico"}, partition="materials"))
        net.register_token(ConceptToken("state.collision", "state", {"en": "collision", "es": "colisión"}, partition="physics"))
        net.register_token(ConceptToken("motion.rebound", "motion", {"en": "rebound", "es": "rebote"}, partition="physics"))
        net.connect("mat.elastic", "ENABLES", "motion.rebound")
        # Higher-order hyperedge MUST require BOTH premises (never fires from elastic alone!)
        net.add_rule(HyperRuleNode(
            "r_rebound",
            premises=frozenset({"mat.elastic", "state.collision"}),
            exceptions=frozenset({"state.frozen"}),
            conclusion="motion.rebound",
            partition="physics",
        ))
        self.assertEqual(net.deduce_reachable({"mat.elastic"}, "motion.rebound")[0], "unknown")
        st_t, stats_t = net.deduce_reachable({"mat.elastic", "state.collision"}, "motion.rebound")
        self.assertEqual(st_t, "true")
        self.assertEqual(stats_t.partitions_loaded, 1)
        self.assertEqual(net.deduce_reachable({"mat.elastic", "state.collision", "state.frozen"}, "motion.rebound")[0], "unknown")
        self.assertTrue(net.find_path("mat.elastic", "motion.rebound", relation="ENABLES")[0])
        self.assertFalse(net.find_path("mat.elastic", "motion.rebound", relation="CONTAINS")[0])

    def test_autoresearch_cycle11_watched_engine_and_sqlite_store(self) -> None:
        import tempfile
        from pathlib import Path
        from concept.knowledge.sqlite_store import REAL_SEED_FACTS, SQLiteKnowledgeStore
        from concept.tokens.watched_engine import HornRule, WatchedRuleEngine, reference_fixpoint_horn

        # 1. Delayed premise arrival order completeness (rare premise arrives first, common second!)
        rules = [
            HornRule("r1", frozenset({"hub", "rare_a"}), "mid"),
            HornRule("r2", frozenset({"mid", "common_b"}), "goal"),
            *[HornRule(f"d{i}", frozenset({"hub", f"unused_{i}"}), f"o{i}") for i in range(200)],
        ]
        eng = WatchedRuleEngine(rules)
        ok, stats = eng.deduce(["rare_a", "hub", "common_b"], "goal")
        ref_ok, _ = reference_fixpoint_horn(rules, {"rare_a", "hub", "common_b"}, "goal")
        self.assertTrue(ok)
        self.assertEqual(ok, ref_ok)
        self.assertLess(stats.rules_examined, 10)  # never scans 200 hub distractors!

        # 2. SQLite disk-backed store lookup & arithmetic application
        with tempfile.TemporaryDirectory() as td:
            store = SQLiteKnowledgeStore(Path(td) / "k.db")
            store.bulk_insert(list(REAL_SEED_FACTS))
            t_yr = int(store.get_by_subject("transistor_invention_bell_labs")[0].value)
            m_yr = int(store.get_by_subject("apollo_11_moon_landing")[0].value)
            self.assertEqual(m_yr - t_yr, 22)
            store.close()

    def test_autoresearch_cycle12_anti_unify_and_persistence(self) -> None:
        import tempfile
        from pathlib import Path
        from concept.benchmarks.intelligence.arc_procedural import PRIMITIVE_OPS
        from concept.benchmarks.intelligence.cognitive_dsl import apply_masked
        from concept.tokens.anti_unify import ExprNode, anti_unify, execute_expr
        from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary

        # 1. Structural anti-unification discovers parameterized APPLY(PRIM('rot90'), SELECT_COLOR(?v0))
        e1 = ExprNode("APPLY", (ExprNode("PRIM", ("rot90",)), ExprNode("SELECT_COLOR", (1,))))
        e2 = ExprNode("APPLY", (ExprNode("PRIM", ("rot90",)), ExprNode("SELECT_COLOR", (2,))))
        lgg = anti_unify(e1, e2)
        params = lgg.variables()
        self.assertEqual(params, ("v0",))
        self.assertEqual(lgg.pretty(), "APPLY(PRIM('rot90'), SELECT_COLOR(?v0))")

        # Substitute unseen argument and verify execution
        g = ((0, 4, 0), (0, 4, 4), (0, 0, 0))
        concrete = lgg.substitute({"v0": 4})
        self.assertEqual(
            execute_expr(concrete, g, PRIMITIVE_OPS, apply_masked),
            apply_masked(g, 4, PRIMITIVE_OPS["rot90"]),
        )

        # 2. Pure-JSON persistence & dependency invalidation
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "cog_tokens.json"
            lib = CognitiveTokenLibrary()
            lib.register(CognitiveToken(
                immutable_id="tok:rot90_selected",
                template=lgg,
                param_names=params,
                dependencies=("prim:rot90",),
            ))
            self.assertGreater(lib.save_json(p), 0)
            reloaded = CognitiveTokenLibrary.load_json(p)
            tok = reloaded.tokens.get("tok:rot90_selected")
            self.assertIsNotNone(tok)
            self.assertEqual(tok.param_names, ("v0",))
            self.assertEqual(len(reloaded.invalidate_dependency("prim:rot90")), 1)
            self.assertNotIn("tok:rot90_selected", reloaded.tokens)

        # 3. Rectangular grid shape guard in apply_masked (caught by ARC-AGI-1 baseline)
        rect = ((1, 0, 2), (0, 1, 0))
        self.assertEqual(apply_masked(rect, 1, PRIMITIVE_OPS["rot90"]), rect)

    def test_autoresearch_cycle13_objects_acquisition_and_closure(self) -> None:
        from concept.perception.objects import CONCEPT_URIS, analyze_scene, extract_objects, same_shape
        from concept.perception.spatial_ops import InvalidOperation, apply_object_masked, rot90_rect
        from concept.tokens.acquisition_loop import discover_and_promote_abstractions, solve_with_cognitive_tokens
        from concept.tokens.anti_unify import ExprNode
        from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary
        from concept.tokens.watched_engine import HornRule, WatchedRuleEngine, reference_fixpoint_horn

        # 1. Production closure() matches textbook oracle & distinguishes budget exhaustion
        rules = [
            HornRule("r0", frozenset(), "a"),
            HornRule("r1", frozenset({"a", "b"}), "c"),
            HornRule("r2", frozenset({"c"}), "a"),  # cycle
        ]
        eng = WatchedRuleEngine(rules)
        res = eng.closure({"b"}, record_proofs=True)
        _, ref = reference_fixpoint_horn(rules, {"b"}, "c")
        self.assertTrue(res.completed)
        self.assertEqual(res.derived_facts, ref)
        self.assertEqual(res.status_for("c"), "true")
        self.assertEqual(res.status_for("missing"), "unknown")
        bres = eng.closure({"b"}, max_rules_examined=1)
        self.assertTrue(bres.budget_exhausted)
        self.assertEqual(bres.status_for("missing"), "budget_exhausted")

        # 2. Object perception: enclosed hole, strict enclosure, non-zero bg, rotation equiv
        g = (
            (2, 2, 2, 0, 3, 0),
            (2, 4, 2, 0, 3, 3),
            (2, 2, 2, 0, 0, 0),
        )
        rep = analyze_scene(g, scene_id="t13", background=0)
        by_c = {o.primary_color: o for o in rep.objects}
        self.assertEqual(by_c[2].holes, 1)
        self.assertTrue(any(r.predicate == CONCEPT_URIS["encloses"] for r in rep.relations))
        self.assertIsInstance(apply_object_masked(((1, 2, 3), (4, 5, 6)), 1, rot90_rect), InvalidOperation)
        # Same shape ignores rotation & color when requested, strict rejects
        l1 = extract_objects(((3, 0), (3, 3)))[0]
        l2 = extract_objects(((5, 5), (0, 5)))[0]
        self.assertTrue(same_shape(l1, l2, ignore_rotation=True, ignore_reflection=True, ignore_color=True))
        self.assertFalse(same_shape(l1, l2, ignore_rotation=False, ignore_color=False))

        # 3. Typed anti-unification + transitive cascade invalidation
        p1 = ExprNode("APPLY", (ExprNode("PRIM", ("rot90",)), ExprNode("SELECT_COLOR", (1,))))
        p2 = ExprNode("APPLY", (ExprNode("PRIM", ("rot90",)), ExprNode("SELECT_COLOR", (2,))))
        lib = CognitiveTokenLibrary()
        promo = discover_and_promote_abstractions([p1, p2], lib, min_support=2, max_vars=1)
        self.assertEqual(len(promo.promoted), 1)
        tok = lib.tokens[promo.promoted[0]]
        self.assertEqual(tok.template.variables_typed(), [("v0", "color")])

        # Cascade A -> B -> C
        lib2 = CognitiveTokenLibrary()
        lib2.register(CognitiveToken("A", ExprNode("PRIM", ("rot90",)), (), dependencies=("prim:rot90",)))
        lib2.register(CognitiveToken("B", ExprNode("CALL", ("A",)), (), dependencies=("A",)))
        lib2.register(CognitiveToken("C", ExprNode("CALL", ("B",)), (), dependencies=("B",)))
        self.assertEqual(lib2.invalidate_dependency("prim:rot90"), ["A", "B", "C"])

        # 4. Autonomous property_diff binding on unseen color=5
        demo_in = ((5, 0, 0), (5, 5, 0), (0, 0, 9))
        demo_out = apply_object_masked(demo_in, 5, rot90_rect)
        pred, bound, binds = solve_with_cognitive_tokens([(demo_in, demo_out)], demo_in, lib, binding_strategy="property_diff")
        self.assertEqual(pred, demo_out)
        self.assertEqual(binds, 1)
        self.assertIn("5", bound.pretty())

    def test_autoresearch_cycle14_recursive_acquisition_and_strict_invalid_op(self) -> None:
        from concept.perception.objects import extract_objects
        from concept.perception.relational_ops import match_objects_correspondence
        from concept.perception.spatial_ops import InvalidOperation, SearchBudget
        from concept.tokens.anti_unify import ExprNode, expanded_prim_cost
        from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary
        from concept.tokens.compositional_solver import (
            eval_expr_strict,
            promote_fortified,
            synthesize_compositional,
        )

        # 1. Strict InvalidOperation propagation through SEQ (never masks failure as identity!)
        bad = ExprNode("SEQ", (
            ExprNode("APPLY", (ExprNode("PRIM", ("rot90",)), ExprNode("SELECT_COLOR", (1,)))),
            ExprNode("PRIM", ("flip_h",)),
        ))
        self.assertIsInstance(eval_expr_strict(bad, ((1, 2, 3), (4, 5, 6))), InvalidOperation)

        # 2. Genuine Gen1 -> Gen2 recursive acquisition & MDL check
        lib = CognitiveTokenLibrary()
        g1_progs = []
        for col in (1, 2):
            e = ExprNode("APPLY", (ExprNode("PRIM", ("rot90",)), ExprNode("SELECT_COLOR", (col,))))
            g = ((col, 0, 0, 0), (col, col, 0, 0), (0, 0, 0, 9), (0, 0, 0, 0))
            o = eval_expr_strict(e, g)
            r = synthesize_compositional([(g, o)], g, max_depth=1, budget=SearchBudget(max_candidates=200))
            self.assertIsNotNone(r.program)
            g1_progs.append(r.program)
        p1 = promote_fortified(g1_progs, lib, prefix="tok:g1")
        self.assertEqual(len(p1.promoted), 1)
        g1_id = p1.promoted[0]
        self.assertGreater(p1.dl_savings_nodes[g1_id], 0)

        g2_progs = []
        for col in (3, 4):
            e = ExprNode("SEQ", (
                ExprNode("APPLY", (ExprNode("PRIM", ("rot90",)), ExprNode("SELECT_COLOR", (col,)))),
                ExprNode("PRIM", ("shift_right_1",)),
            ))
            g = ((col, 0, 0, 0), (col, col, 0, 0), (0, 0, 0, 9), (0, 0, 0, 0))
            o = eval_expr_strict(e, g)
            r = synthesize_compositional([(g, o)], g, token_lib=lib, max_depth=2, budget=SearchBudget(max_candidates=400))
            self.assertIn(g1_id, r.used_tokens)
            g2_progs.append(r.program)
        p2 = promote_fortified(g2_progs, lib, prefix="tok:g2")
        self.assertEqual(len(p2.promoted), 1)
        g2_id = p2.promoted[0]
        self.assertIn(g1_id, lib.tokens[g2_id].dependencies)
        self.assertEqual(expanded_prim_cost(lib.tokens[g2_id].template, lib), 2)
        self.assertEqual(lib.validate_integrity(), [])

        # Transitive invalidation removes BOTH g1 and g2
        removed = lib.invalidate_dependency("prim:rot90")
        self.assertEqual(removed, [g1_id, g2_id])

        # 3. Object correspondence separates disconnected same-color objects
        in_o = extract_objects(((2, 2, 0, 2), (2, 0, 0, 2), (0, 0, 0, 0)), scene_id="in")
        out_o = extract_objects(((0, 2, 2, 0), (0, 2, 0, 0), (0, 0, 0, 5)), scene_id="out")
        matches, um_in, _ = match_objects_correspondence(in_o, out_o, max_cost=2.0)
        self.assertEqual(len(matches), 1)
        self.assertEqual(len(um_in), 1)

    def test_autoresearch_cycle15_goal_directed_and_ranker(self) -> None:
        from concept.perception.spatial_ops import SearchBudget
        from concept.tokens.anti_unify import ExprNode
        from concept.tokens.compositional_solver import eval_expr_strict
        from concept.tokens.goal_directed_solver import (
            derive_effect_signatures,
            order_ops_goal_directed,
            solve_goal_directed,
        )
        from concept.tokens.neural_ranker import extract_demo_features

        prims = ("rot90", "flip_h", "tile_2x2", "crop_nonzero", "transpose")
        sigs = derive_effect_signatures(prims, n_probes=8, seed=777)
        self.assertTrue(sigs["tile_2x2"].expands_h)
        self.assertTrue(sigs["tile_2x2"].expands_w)
        self.assertTrue(sigs["rot90"].swaps_hw)
        self.assertTrue(sigs["flip_h"].preserves_dims)

        g = ((1, 2), (3, 0))
        o = eval_expr_strict(ExprNode("PRIM", ("tile_2x2",)), g)
        ordered, n_pri = order_ops_goal_directed([(g, o)], prims, sigs)
        self.assertEqual(ordered[0], "tile_2x2")
        self.assertGreaterEqual(n_pri, 1)

        res, used_fb = solve_goal_directed([(g, o)], g, sigs, prim_names=prims, include_masked=False, max_depth=1, budget=SearchBudget(max_candidates=20))
        self.assertEqual(res.predicted, o)
        self.assertFalse(used_fb)
        self.assertEqual(len(extract_demo_features([(g, o)])), 16)

    def test_autoresearch_cycle16_leak_free_and_selective_activation(self) -> None:
        from concept.perception.spatial_ops import SearchBudget
        from concept.tokens.anti_unify import ExprNode, anti_unify
        from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary
        from concept.tokens.compositional_solver import eval_expr_strict, synthesize_compositional
        from concept.tokens.selective_activation import (
            SelectiveCognitiveIndex,
            solve_arc_task_leak_free,
            solve_selective,
        )

        # 1. Mandatory hidden-answer independence test: solver CANNOT receive test outputs
        demos = [(((1, 2), (0, 3)), ((2, 1), (3, 0)))]  # unambiguously flip_h
        test_inputs = [((3, 0), (0, 4)), ((5, 6), (0, 0))]
        tp1 = solve_arc_task_leak_free(demos, test_inputs, max_candidates=100, max_depth=1)
        tp2 = solve_arc_task_leak_free(demos, test_inputs, max_candidates=100, max_depth=1)
        self.assertEqual(tp1.program_str, tp2.program_str)
        self.assertEqual(tp1.predictions, tp2.predictions)
        self.assertEqual(tp1.budget.candidates_evaluated, tp2.budget.candidates_evaluated)
        # Single committed program applied consistently across BOTH test inputs
        self.assertEqual(tp1.predictions, [((0, 3), (4, 0)), ((6, 5), (0, 0))])

        # 2. CALL argument type inference regression guard (root cause of Cycle 15 Gen-3 break)
        c1 = ExprNode("SEQ", (ExprNode("CALL", ("tok:g1_0", 4)), ExprNode("PRIM", ("shift_right_1",))))
        c2 = ExprNode("SEQ", (ExprNode("CALL", ("tok:g1_0", 5)), ExprNode("PRIM", ("shift_right_1",))))
        lgg = anti_unify(c1, c2)
        self.assertEqual(lgg.variables_typed(), [("v0", "color")])

        # 3. Selective activation resists 40 unrelated executable distractor tokens at b=25
        dlib = CognitiveTokenLibrary()
        for i in range(40):
            op = ("tile_2x2", "concat_h_flip", "concat_v_flip", "crop_nonzero", "scale_2x")[i % 5]
            dlib.register(CognitiveToken(f"dist:{i}", ExprNode("PRIM", (op,)), (), provenance="distractor"))
        idx = SelectiveCognitiveIndex(dlib)
        g = ((1, 2, 0), (0, 3, 0), (0, 0, 0))
        o = eval_expr_strict(ExprNode("PRIM", ("flip_h",)), g)
        ru = synthesize_compositional([(g, o)], g, token_lib=dlib, max_depth=1, budget=SearchBudget(25))
        rs, _, n_ret = solve_selective([(g, o)], g, idx, max_depth=1, budget=SearchBudget(25))
        self.assertNotEqual(ru.predicted, o)  # unindexed collapses under clutter!
        self.assertEqual(rs.predicted, o)     # selective stays immune!
        self.assertEqual(n_ret, 0)

    def test_autoresearch_cycle17_relational_gates_abc(self) -> None:
        from concept.perception.relational_engine import (
            AmbiguousSelection,
            RelationalProgram,
            RelationalToken,
            RelationalTokenLibrary,
            execute_relational_program,
            grid_to_scene,
            select_object,
            synthesize_relational,
        )
        from concept.perception.spatial_ops import InvalidOperation

        def _scene(col: int, ref_col: int, h: int, w: int) -> tuple[tuple[int, ...], ...]:
            g = [[0] * w for _ in range(h)]
            for dr, dc in ((0, 0), (1, 0), (2, 0), (2, 1)):
                g[dr][dc] = col
            # Disconnected distractor SHARING exact same color `col`!
            g[h - 1][w - 1] = col
            g[h - 1][w - 2] = col
            g[1][w // 2] = ref_col
            return tuple(tuple(r) for r in g)

        # Explicit ambiguity & out-of-bounds guards
        tied = grid_to_scene(((2, 2, 0, 3, 3),))
        self.assertIsInstance(select_object(tied.objects, "largest"), AmbiguousSelection)
        s_small = _scene(2, 5, 5, 5)
        self.assertIsInstance(execute_relational_program(RelationalProgram("largest", "smallest", "rot90", "next_to_right"), _scene(2, 5, 4, 4)), InvalidOperation)

        s1, s2, s_unseen = _scene(2, 5, 8, 9), _scene(3, 7, 9, 10), _scene(4, 8, 10, 11)
        fa = RelationalProgram("largest", "largest", "rot90", "stay")
        fb = RelationalProgram("largest", "smallest", "identity", "next_to_right")
        comp = RelationalProgram("largest", "smallest", "rot90", "next_to_right")

        # Independently acquire Family A and Family B
        dfa, _, _ = synthesize_relational([(s1, execute_relational_program(fa, s1)), (s2, execute_relational_program(fa, s2))], s_unseen)
        dfb, _, _ = synthesize_relational([(s1, execute_relational_program(fb, s1)), (s2, execute_relational_program(fb, s2))], s_unseen)
        self.assertIsNotNone(dfa)
        self.assertIsNotNone(dfb)

        lib = RelationalTokenLibrary()
        lib.register(RelationalToken("rel:A", "transform", dfa.target_sel, dfa.ref_sel, dfa.local_op, dfa.rel_op))
        lib.register(RelationalToken("rel:B", "place", dfb.target_sel, dfb.ref_sel, dfb.local_op, dfb.rel_op))

        # Novel composition A + B solved faster using acquired tokens on unseen config!
        dc = [(s1, execute_relational_program(comp, s1)), (s2, execute_relational_program(comp, s2))]
        to = execute_relational_program(comp, s_unseen)
        p_fresh, pred_fresh, b_fresh = synthesize_relational(dc, s_unseen, rel_lib=None)
        p_exp, pred_exp, b_exp = synthesize_relational(dc, s_unseen, rel_lib=lib)
        self.assertEqual(pred_fresh, to)
        self.assertEqual(pred_exp, to)
        self.assertEqual(p_exp.transform_token_id, "rel:A")
        self.assertEqual(p_exp.place_token_id, "rel:B")
        self.assertLess(b_exp.candidates_evaluated, b_fresh.candidates_evaluated)

    def test_autoresearch_cycle18_unified_call_multi_entity_and_promotion(self) -> None:
        from concept.perception.multi_entity import (
            NUMERIC_PREDICATES,
            apply_conditional_recolor,
            apply_same_shape_as_ref_recolor,
            filter_map_collection,
            make_unified_rel_hooks,
            synthesize_conditional_recolor,
        )
        from concept.perception.spatial_ops import InvalidOperation, SPATIAL_PRIMITIVES, apply_object_masked
        from concept.tokens.anti_unify import ExprNode, execute_expr
        from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary
        from concept.tokens.compositional_solver import promote_fortified

        # 1. Genuine live executable CALL inside unified CognitiveTokenLibrary
        lib = CognitiveTokenLibrary()
        lib.register(CognitiveToken("tok:x", ExprNode("REL_LOCAL", ("largest", "rot90")), (), dependencies=("prim:rel_local",)))
        lib.register(CognitiveToken("tok:p", ExprNode("REL_PLACE", ("largest", "smallest", "next_to_right")), (), dependencies=("prim:rel_place",)))
        lib.register(CognitiveToken("tok:hp", ExprNode("SEQ", (ExprNode("CALL", ("tok:x",)), ExprNode("CALL", ("tok:p",)))), (), dependencies=("tok:x", "tok:p")))
        g = (
            (2, 0, 0, 0, 5, 0, 0, 0, 0),
            (2, 2, 0, 0, 0, 0, 0, 0, 0),
            (2, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 0, 0, 0, 2, 2),
        )
        trace = []
        out = execute_expr(
            ExprNode("CALL", ("tok:hp",)), g, SPATIAL_PRIMITIVES, apply_object_masked,
            token_lib=lib, _invalid_cls=InvalidOperation, _trace=trace, _rel_hooks=make_unified_rel_hooks(),
        )
        self.assertIsInstance(out, tuple)
        called_ids = [arg for op, arg in trace if op == "CALL"]
        self.assertEqual(called_ids, ["tok:hp", "tok:x", "tok:p"])
        # Deleting tok:x MUST raise KeyError (proving CALL is NOT copied metadata!)
        del lib.tokens["tok:x"]
        with self.assertRaises(KeyError):
            execute_expr(
                ExprNode("CALL", ("tok:hp",)), g, SPATIAL_PRIMITIVES, apply_object_masked,
                token_lib=lib, _invalid_cls=InvalidOperation, _rel_hooks=make_unified_rel_hooks(),
            )

        # 2. Multi-entity conditional recolor + same-shape iteration (solid 4-cell distractor disambiguates has_hole!)
        sc = ((2, 2, 2, 0, 3, 3), (2, 0, 2, 0, 3, 3), (2, 2, 2, 0, 0, 4))
        so = apply_conditional_recolor(sc, "has_hole", 8)
        disc, pred, _ = synthesize_conditional_recolor([(sc, so)], sc)
        self.assertEqual(disc, ("has_hole", 8))
        self.assertEqual(pred, so)
        # Same-shape iteration ignores rotation & color
        sh = ((1, 0, 3, 3), (1, 1, 0, 3), (4, 4, 0, 0))
        self.assertEqual(sum(1 for r in apply_same_shape_as_ref_recolor(sh, 1, 9) for v in r if v == 9), 3)

        # 3. Cross-domain shared filter_map_collection
        self.assertEqual(filter_map_collection([1, 4, 2, 7], NUMERIC_PREDICATES["gt_3"], lambda x: x * 10), [1, 40, 2, 70])

        # 4. Multi-pair promote_fortified no longer stalls when first 2 programs have different ops!
        lib_p = CognitiveTokenLibrary()
        progs = [
            ExprNode("APPLY", (ExprNode("PRIM", ("rot90",)), ExprNode("SELECT_COLOR", (1,)))),
            ExprNode("APPLY", (ExprNode("PRIM", ("flip_h",)), ExprNode("SELECT_COLOR", (2,)))),
            ExprNode("APPLY", (ExprNode("PRIM", ("rot90",)), ExprNode("SELECT_COLOR", (3,)))),
        ]
        rep = promote_fortified(progs, lib_p, min_support=2, max_vars=1, prefix="tok:mp")
        self.assertGreaterEqual(len(rep.promoted), 1)

    def test_autoresearch_cycle19_experience_assisted_and_dep_closure(self) -> None:
        from concept.perception.multi_entity import make_unified_rel_hooks
        from concept.perception.spatial_ops import InvalidOperation, SPATIAL_PRIMITIVES, SearchBudget, apply_object_masked
        from concept.tokens.anti_unify import ExprNode, execute_expr
        from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary
        from concept.tokens.compositional_solver import eval_expr_strict, synthesize_compositional

        # 1. Dependency-selective execution: exec_lib resolves nested CALLs NOT in token_lib frontier
        full_lib = CognitiveTokenLibrary()
        full_lib.register(CognitiveToken("tok:x", ExprNode("REL_LOCAL", ("largest", "rot90")), (), dependencies=("prim:rel_local",)))
        full_lib.register(CognitiveToken("tok:p", ExprNode("REL_PLACE", ("largest", "smallest", "next_to_right")), (), dependencies=("prim:rel_place",)))
        full_lib.register(CognitiveToken("tok:r", ExprNode("SEQ", (ExprNode("CALL", ("tok:x",)), ExprNode("CALL", ("tok:p",)))), (), dependencies=("tok:x", "tok:p")))
        frontier_only = CognitiveTokenLibrary()
        frontier_only.register(full_lib.tokens["tok:r"])

        g_rel = (
            (2, 0, 0, 0, 5, 0, 0, 0, 0),
            (2, 2, 0, 0, 0, 0, 0, 0, 0),
            (2, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 0, 0, 0, 2, 2),
        )
        out_ok = execute_expr(
            ExprNode("CALL", ("tok:r",)), g_rel, SPATIAL_PRIMITIVES, apply_object_masked,
            token_lib=full_lib, _invalid_cls=InvalidOperation, _rel_hooks=make_unified_rel_hooks(),
        )
        self.assertIsInstance(out_ok, tuple)
        with self.assertRaises(KeyError):
            execute_expr(
                ExprNode("CALL", ("tok:r",)), g_rel, SPATIAL_PRIMITIVES, apply_object_masked,
                token_lib=frontier_only, _invalid_cls=InvalidOperation, _rel_hooks=make_unified_rel_hooks(),
            )

        # 2. Competitive interleaving keeps global primitives reachable even with acquired tokens
        lib_t = CognitiveTokenLibrary()
        lib_t.register(CognitiveToken("tok:c0", ExprNode("APPLY", (ExprNode("PRIM", ("rot90",)), ExprNode("SELECT_COLOR", (1,)))), ()))
        g_gl = ((1, 2, 0), (0, 3, 0), (0, 0, 0))
        o_gl = eval_expr_strict(ExprNode("PRIM", ("flip_h",)), g_gl)
        r_int = synthesize_compositional([(g_gl, o_gl)], g_gl, token_lib=lib_t, interleave_tokens=True, max_depth=1, budget=SearchBudget(25))
        self.assertEqual(r_int.predicted, o_gl)

    def test_autoresearch_cycle20_continuous_learner_and_resume(self) -> None:
        import tempfile
        from pathlib import Path
        from concept.benchmarks.autoresearch_cycle20 import _make_demos
        from concept.tokens.continuous_learner import ContinuousLearner

        teacher = ContinuousLearner()
        l1a, _, _ = _make_demos(1, 1, 10)
        l1b, _, _ = _make_demos(1, 2, 20)
        l2a, _, _ = _make_demos(2, 3, 30)
        l2b, _, _ = _make_demos(2, 4, 40)
        promoted = teacher.teach([l1a, l1b, l2a, l2b], max_depth=2, budget_n=500)
        self.assertEqual(len(promoted), 2)

        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "learner.json"
            self.assertGreater(teacher.save(p), 0)
            student = ContinuousLearner.load(p)
            hd, hti, hto = _make_demos(2, 5, 55)
            pred, prog, cands = student.solve(hd, hti, max_depth=2, budget_n=250)
            self.assertEqual(pred, hto)
            self.assertLessEqual(cands, 5)
            exp = student.explain(prog, hti)
            self.assertTrue(exp["valid"])
            self.assertEqual(exp["expanded_prim_cost"], 2)

    def test_autoresearch_cycle21_quantitative_and_mixed_domain(self) -> None:
        from fractions import Fraction
        from concept.perception.spatial_ops import SearchBudget
        from concept.quantitative.engine import (
            MathError,
            discover_math_expr,
            eval_math_expr,
            generalize_math_programs,
        )
        from concept.tokens.anti_unify import ExprNode
        from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary
        from concept.tokens.compositional_solver import eval_expr_strict
        from concept.tokens.selective_activation import SelectiveCognitiveIndex, solve_selective

        lib = CognitiveTokenLibrary()
        p1, _ = discover_math_expr([({"x": x}, 2 * x + 3) for x in (1, 2, 3, 4)])
        p2, _ = discover_math_expr([({"x": x}, 5 * x + 7) for x in (1, 2, 3, 4)])
        self.assertIsNotNone(p1)
        self.assertIsNotNone(p2)

        # Negative semantic validation MUST reject bad demos
        bad_tok, bad_st = generalize_math_programs(
            [p1, p2], lib, "tok:bad",
            val_demos=[({"x": 2}, 99)], val_param_env={"v0": 4, "v1": 6}, max_vars=2,
        )
        self.assertIsNone(bad_tok)
        self.assertEqual(bad_st, "semantic_validation_failed")

        # Positive semantic validation MUST promote multi-param affine template
        tok, st = generalize_math_programs(
            [p1, p2], lib, "tok:aff",
            val_demos=[({"x": 2}, 14), ({"x": 5}, 26)], val_param_env={"v0": 4, "v1": 6}, max_vars=2,
        )
        self.assertIsNotNone(tok)
        self.assertEqual(st, "promoted_validated")
        self.assertEqual(tok.param_names, ("v0", "v1"))

        # Exact Fraction evaluation + explicit div0 error
        self.assertEqual(
            eval_math_expr(ExprNode("CALL", ("tok:aff", 7, 11)), {"x": Fraction(3, 2)}, lib),
            Fraction(43, 2),
        )
        self.assertIsInstance(eval_math_expr(ExprNode("DIV", (1, 0)), {}, lib), MathError)

        # Mixed-domain zero interference: quant token NOT retrieved for visual task
        idx = SelectiveCognitiveIndex(lib)
        g = ((1, 2, 0), (0, 3, 0), (0, 0, 0))
        o = eval_expr_strict(ExprNode("PRIM", ("flip_h",)), g)
        res, _, ret = solve_selective([(g, o)], g, idx, max_depth=1, budget=SearchBudget(25))
        self.assertEqual(ret, 0)
        self.assertEqual(res.predicted, o)

    def test_autoresearch_cycle22_bottom_up_and_branching(self) -> None:
        from fractions import Fraction
        from concept.quantitative.bottom_up_synth import (
            extract_actual_dependencies,
            synthesize_bottom_up,
            validate_and_register_token,
        )
        from concept.quantitative.engine import eval_math_expr
        from concept.tokens.anti_unify import ExprNode, ParamVar
        from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary

        # 1. Generalized bottom-up synthesis discovers non-linear x*y + x (impossible in Cycle 21!)
        envs = [{"x": 2, "y": 3}, {"x": 5, "y": 1}, {"x": 4, "y": 2}]
        target = ExprNode("ADD", (ExprNode("MUL", (ExprNode("VAR", ("x",)), ExprNode("VAR", ("y",)))), ExprNode("VAR", ("x",))))
        demos = [(e, eval_math_expr(target, e)) for e in envs]
        res = synthesize_bottom_up(demos, var_names=("x", "y"), const_pool=(1, 2, 3), max_depth=2, max_candidates=1000)
        self.assertIsNotNone(res.expr)
        self.assertEqual(eval_math_expr(res.expr, {"x": 9, "y": 4}), Fraction(45))

        # 2. Explicit validation statuses
        lib = CognitiveTokenLibrary()
        self.assertEqual(validate_and_register_token(lib, "tok:u", ExprNode("ADD", (ParamVar("v"), 1)), ("v",), None), "discovered_unvalidated")
        self.assertEqual(validate_and_register_token(lib, "tok:f", ExprNode("ADD", (ParamVar("v"), 1)), ("v",), [({"v": 2}, 99)]), "validation_failed")
        self.assertEqual(validate_and_register_token(lib, "tok:dbl", ExprNode("MUL", (ParamVar("v"), ExprNode("CONST", (2,)))), ("v",), [({"v": 3}, 6)]), "promoted_validated")
        self.assertEqual(validate_and_register_token(lib, "tok:p3", ExprNode("ADD", (ParamVar("v"), ExprNode("CONST", (3,)))), ("v",), [({"v": 4}, 7)]), "promoted_validated")

        # 3. Autonomous branching composition ADD(CALL(dbl, x), CALL(p3, y)) with exact derived deps
        tgt_b = ExprNode("ADD", (ExprNode("MUL", (ExprNode("VAR", ("x",)), 2)), ExprNode("ADD", (ExprNode("VAR", ("y",)), 3))))
        db = [(e, eval_math_expr(tgt_b, e)) for e in [{"x": 1, "y": 2}, {"x": 3, "y": 4}, {"x": 5, "y": 1}, {"x": 2, "y": 6}]]
        rb = synthesize_bottom_up(db, var_names=("x", "y"), const_pool=(1, 2, 3), token_lib=lib, max_depth=2, max_candidates=2000)
        self.assertIsNotNone(rb.expr)
        self.assertEqual(set(rb.used_tokens), {"tok:dbl", "tok:p3"})
        self.assertIn("tok:dbl", extract_actual_dependencies(rb.expr))
        self.assertIn("tok:p3", extract_actual_dependencies(rb.expr))
        self.assertEqual(eval_math_expr(rb.expr, {"x": Fraction(5, 2), "y": Fraction(7, 2)}, lib), Fraction(23, 2))

    def test_autoresearch_cycle23_world_causal_and_law_discovery(self) -> None:
        from fractions import Fraction
        from concept.quantitative.bottom_up_synth import synthesize_bottom_up, validate_and_register_token
        from concept.quantitative.engine import eval_math_expr
        from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary
        from concept.world.causal_world import DimensionError, Observation, PhysicalWorld, Quantity, WorldEntity

        # 1. Dimension check
        with self.assertRaises(DimensionError):
            Quantity(1.0, "kg").add(Quantity(2.0, "m"))

        # 2. Unfamiliar object, counterfactuals, irrelevant props & explicit unknown
        w = PhysicalWorld()
        w.add_entity(WorldEntity(
            "ZORB_001", "concept:entity/unfamiliar", "unknown",
            properties={"mass": Quantity(0.6, "kg"), "volume": Quantity(0.002, "m^3"),
                        "restitution": Quantity(0.8, "1", "observed"), "surface_rigid": True},
            irrelevant_meta={"color": "orange", "owner": "Alex"},
        ))
        w.add_entity(WorldEntity("MYSTERY", "concept:entity/unknown", "unknown", properties={}))
        self.assertEqual(w.predict_rebound("ZORB_001", 2.0).value, 1.28)
        self.assertEqual(w.predict_buoyancy("ZORB_001").outcome, "floats")
        self.assertEqual(w.predict_rebound("MYSTERY", 2.0).status, "unknown")
        self.assertTrue(w.counterfactual("ZORB_001", "rebound", {"restitution": Quantity(0.3, "1")}, drop_height_m=2.0)["changed"])
        self.assertFalse(w.counterfactual("ZORB_001", "rebound", {"color": "blue", "owner": "Sam"}, drop_height_m=2.0)["changed"])

        # 3. Observation-driven revision -> new 4m drop
        rev = w.observe_and_revise_restitution(Observation("ZORB_001", "drop", {"drop_height_m": 2.0, "surface_rigid": True}, 0.5, "m"))
        self.assertEqual(rev["inferred_restitution"], 0.5)
        self.assertEqual(w.predict_rebound("ZORB_001", 4.0).value, 1.0)

        # 4. Autonomous discovery of density law rho = m / V
        demos = [({"m": 6, "V": 2}, 3), ({"m": 10, "V": 5}, 2), ({"m": 12, "V": 3}, 4)]
        law = synthesize_bottom_up(demos, var_names=("m", "V"), const_pool=(1, 2), max_depth=1, max_candidates=200)
        self.assertIsNotNone(law.expr)
        self.assertEqual(eval_math_expr(law.expr, {"m": 7, "V": 2}), Fraction(7, 2))
        lib = CognitiveTokenLibrary()
        self.assertEqual(validate_and_register_token(lib, "tok:rho", law.expr, (), [({"m": 15, "V": 3}, 5)]), "promoted_validated")

    def test_autoresearch_cycle24_causal_pathways_and_learned_density(self) -> None:
        from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary
        from concept.world.causal_world import DimensionError
        from concept.world.principle_engine import (
            CausalReasoner, DIM_ACCEL, DIM_DENSITY, DIM_ENERGY, DIM_FORCE,
            DIM_LENGTH, DIM_MASS, DIM_VOLUME, DimQuantity, ExecutablePrinciple,
            UnifiedEntity, acquire_and_ground_law,
        )

        # 1. Exact (M, L, T) dimensional algebra
        self.assertTrue(DIM_MASS.div(DIM_VOLUME).matches(DIM_DENSITY))
        self.assertTrue(DIM_MASS.mul(DIM_ACCEL).matches(DIM_FORCE))
        self.assertTrue(DIM_FORCE.mul(DIM_LENGTH).matches(DIM_ENERGY))
        with self.assertRaises(DimensionError):
            DimQuantity(1.0, DIM_MASS).add(DimQuantity(2.0, DIM_LENGTH))

        # 2. Learned-density integration: before=unknown -> acquire -> after=floats -> ablate=unknown
        lib = CognitiveTokenLibrary()
        r = CausalReasoner(lib)
        env = {"fluid_density": DimQuantity(1000.0, DIM_DENSITY)}
        r.add_entity(UnifiedEntity("ZORB", "concept:entity/unfamiliar", {
            "mass": DimQuantity(0.6, DIM_MASS), "volume": DimQuantity(0.002, DIM_VOLUME),
            "color": "orange", "owner": "Alex",
        }))
        r.register_principle(ExecutablePrinciple(
            "pr:buoy", "buoyancy", (("density", DIM_DENSITY), ("fluid_density", DIM_DENSITY)),
            None, classifier=lambda a: "floats" if a["density"].value < a["fluid_density"].value else "sinks",
        ))
        self.assertEqual(r.query("ZORB", "buoyancy", env_props=env).status, "unknown")

        pr_rho, st_rho, _ = acquire_and_ground_law(
            [({"mass": 6, "volume": 2}, 3), ({"mass": 10, "volume": 5}, 2), ({"mass": 12, "volume": 3}, 4)],
            [({"mass": 15, "volume": 3}, 5), ({"mass": 3, "volume": 2}, 1.5)],
            var_names=("mass", "volume"), output_name="density",
            input_dims=(DIM_MASS, DIM_VOLUME), output_dim=DIM_DENSITY,
            token_id="tok:rho", principle_id="pr:rho", token_lib=lib,
        )
        self.assertEqual(st_rho, "promoted_validated")
        r.register_principle(pr_rho)

        qr = r.query("ZORB", "buoyancy", env_props=env)
        self.assertEqual(qr.status, "derived")
        self.assertEqual(qr.value, "floats")
        self.assertEqual(qr.relevant_leaf_props, ["fluid_density", "mass", "volume"])
        self.assertEqual(qr.trace[0]["token_call"], "tok:rho")

        # Counterfactuals: mass flips floats->sinks, color unchanged
        self.assertTrue(r.counterfactual("ZORB", "buoyancy", {"mass": DimQuantity(3.0, DIM_MASS)}, env_props=env)["changed"])
        self.assertFalse(r.counterfactual("ZORB", "buoyancy", {"color": "purple"}, env_props=env)["changed"])

        # Causal ablation
        self.assertEqual(r.remove_principle_for_token("tok:rho"), 1)
        self.assertEqual(r.query("ZORB", "buoyancy", env_props=env).status, "unknown")

    def test_autoresearch_cycle25_multidomain_crossdomain_and_scaling(self) -> None:
        from fractions import Fraction
        import tempfile
        from pathlib import Path
        from concept.tokens.anti_unify import ExprNode
        from concept.world.knowledge_engine import (
            ExactQty, MultiDomainKnowledgeEngine, PrincipleInput, PrincipleSpec,
        )

        e = MultiDomainKnowledgeEngine()
        # 1. Multi-entity relation + enforced condition
        e.add_entity("CUP", {"capacity": ExactQty(Fraction(1, 2000), "m^3")})
        e.add_entity("BAD_CUP", {"capacity": ExactQty(Fraction(0), "m^3")})
        e.add_entity("WATER", {"density": ExactQty(Fraction(1000), "kg/m^3")})
        e.add_relation("CUP", "contains", "WATER")
        e.add_relation("BAD_CUP", "contains", "WATER")
        e.register_principle(PrincipleSpec(
            "pr:cm", "everyday", "contained_mass", "kg",
            (PrincipleInput("capacity", "m^3"), PrincipleInput("density", "kg/m^3", rel_via="contains")),
            expr=ExprNode("MUL", (ExprNode("VAR", ("capacity",)), ExprNode("VAR", ("density",)))),
            conditions=(("capacity", ">0"),),
        ))
        self.assertEqual(e.query("CUP", "contained_mass").value.value, Fraction(1, 2))
        self.assertEqual(e.query("BAD_CUP", "contained_mass").status, "inapplicable")

        # 2. Autonomous discovery in Electricity + cross-domain Economics cost
        sp_p, st_p, _ = e.teach_relationship(
            [({"voltage": 10, "current": 2}, 20), ({"voltage": 5, "current": 3}, 15)],
            [({"voltage": 120, "current": 5}, 600)],
            domain="electricity", var_names=("voltage", "current"), input_units=("V", "A"),
            output_name="power", output_unit="W", token_id="tok:p", principle_id="pr:p",
        )
        self.assertEqual(st_p, "promoted_validated")
        e.register_principle(PrincipleSpec(
            "pr:ewh", "electricity", "energy_wh", "Wh",
            (PrincipleInput("power", "W"), PrincipleInput("duration", "h")),
            expr=ExprNode("MUL", (ExprNode("VAR", ("power",)), ExprNode("VAR", ("duration",)))),
        ))
        e.register_principle(PrincipleSpec(
            "pr:ekwh", "electricity", "energy_kwh", "kWh",
            (PrincipleInput("energy_wh", "Wh"),),
            expr=ExprNode("DIV", (ExprNode("VAR", ("energy_wh",)), ExprNode("CONST", (1000,)))),
        ))
        e.register_principle(PrincipleSpec(
            "pr:cost", "cross_domain", "operating_cost", "$",
            (PrincipleInput("energy_kwh", "kWh"), PrincipleInput("energy_price", "$/kWh")),
            expr=ExprNode("MUL", (ExprNode("VAR", ("energy_kwh",)), ExprNode("VAR", ("energy_price",)))),
        ))
        e.add_entity("H1", {
            "voltage": ExactQty(Fraction(120), "V"), "current": ExactQty(Fraction(5), "A"),
            "duration": ExactQty(Fraction(4), "h"), "energy_price": ExactQty(Fraction(1, 5), "$/kWh"),
        })

        # 3. Full JSON persistence with ZERO manual principle reconstruction!
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "pkg.json"
            self.assertGreater(e.save_package(p), 0)
            reloaded = MultiDomainKnowledgeEngine.load_package(p)
            qr = reloaded.query("H1", "operating_cost")
            self.assertEqual(qr.value.value, Fraction(12, 25))
            self.assertEqual(qr.tokens_called, ["tok:p"])
            # Ablation
            self.assertEqual(reloaded.remove_principle_for_token("tok:p"), 1)
            self.assertEqual(reloaded.query("H1", "operating_cost").status, "unknown")

        # 4. O(1) lookup with 200 unrelated principles
        for i in range(200):
            e.register_principle(PrincipleSpec(f"u:{i}", "unrelated", f"d_{i}", "1", (PrincipleInput(f"x_{i}", "1"),), expr=ExprNode("VAR", (f"x_{i}",))))
        self.assertEqual(e.query("H1", "operating_cost").principles_examined, 4)

    def test_autoresearch_cycle26_qualitative_temporal_and_cumulative(self) -> None:
        from fractions import Fraction
        from concept.tokens.anti_unify import ExprNode
        from concept.world.knowledge_engine import (
            ExactQty, MultiDomainKnowledgeEngine, PrincipleInput, PrincipleSpec,
        )

        # 1. Fail-closed unknown condition operator + one-to-many relations
        e = MultiDomainKnowledgeEngine()
        e.add_relation("TRAY", "contains", "SPOON")
        e.add_relation("TRAY", "contains", "CUP")
        self.assertEqual(e.get_relations("TRAY", "contains"), ["SPOON", "CUP"])
        e.add_entity("OBJ", {"temp": ExactQty(Fraction(50), "C")})
        e.register_principle(PrincipleSpec(
            "pr:bad", "audit", "bad_out", "cat", (PrincipleInput("temp", "C"),),
            conditions=(("temp", "~=mystery"),), kind="qualitative", qual_output_value="nope",
        ))
        self.assertEqual(e.query("OBJ", "bad_out").status, "unsupported_condition")

        # 2. Functional + temporal circuit with qualitative gate on quantitative cost
        e.add_entity("BAT", {"voltage": ExactQty(Fraction(12), "V"), "charged": ExactQty(True, "bool")})
        e.add_entity("SW", {"state": ExactQty("closed", "cat")})
        e.add_entity("MOT", {"min_voltage": ExactQty(Fraction(9), "V"), "current": ExactQty(Fraction(5), "A")})
        e.add_relation("MOT", "powered_by", "BAT")
        e.add_relation("MOT", "controlled_by", "SW")
        e.register_principle(PrincipleSpec(
            "pr:op", "sys", "operational", "bool",
            (PrincipleInput("charged", "bool", rel_via="powered_by"),
             PrincipleInput("state", "cat", rel_via="controlled_by"),
             PrincipleInput("voltage", "V", rel_via="powered_by"),
             PrincipleInput("min_voltage", "V")),
            conditions=(("charged", "==true"), ("state", "==closed"), ("voltage", ">=:min_voltage")),
            kind="qualitative", qual_output_value=True,
        ))
        e.register_principle(PrincipleSpec(
            "pr:pwr", "elec", "power", "W",
            (PrincipleInput("voltage", "V", rel_via="powered_by"),
             PrincipleInput("current", "A"),
             PrincipleInput("operational", "bool")),
            conditions=(("operational", "==true"),),
            expr=ExprNode("MUL", (ExprNode("VAR", ("voltage",)), ExprNode("VAR", ("current",)))),
        ))
        self.assertEqual(e.query("MOT", "power").value.value, Fraction(60))
        e.apply_event("switch_opens", {"SW": {"state": ExactQty("open", "cat")}})
        self.assertEqual(e.query("MOT", "power").status, "inapplicable")
        self.assertEqual(len(e.history), 1)
        cf = e.counterfactual_event("MOT", "operational", {"SW": {"state": ExactQty("closed", "cat")}})
        self.assertEqual(cf["after_status"], "derived")
        self.assertEqual(e.query("MOT", "operational").status, "inapplicable")

        # 3. Multi-entity bind_as + contradiction detection
        e.add_entity("HOT", {"temperature": ExactQty(Fraction(90), "C")})
        e.add_entity("COLD", {"temperature": ExactQty(Fraction(20), "C")})
        e.add_entity("PAIR", {})
        e.add_relation("PAIR", "a", "HOT")
        e.add_relation("PAIR", "b", "COLD")
        e.register_principle(PrincipleSpec(
            "pr:ht", "thermo", "heat_dir", "cat",
            (PrincipleInput("temperature", "C", rel_via="a"),
             PrincipleInput("temperature", "C", rel_via="b", bind_as="temp_b")),
            kind="qualitative",
            qual_rules=({"if": [["temperature", ">", "$temp_b"]], "then_template": "{ref_temperature}->{ref_temp_b}"},),
        ))
        self.assertEqual(e.query("PAIR", "heat_dir").value.value, "HOT->COLD")

        # 4. Experience-assisted teach_relationship passes self.lib
        el = MultiDomainKnowledgeEngine()
        _, st1, _ = el.teach_relationship(
            [({"x": 3}, 6), ({"x": 4}, 8)], [({"x": 7}, 14)],
            domain="math", var_names=("x",), input_units=("1",),
            output_name="dbl", output_unit="1", token_id="tok:dbl", principle_id="pr:dbl",
            use_library=True,
        )
        self.assertEqual(st1, "promoted_validated")
        self.assertIn("tok:dbl", el.lib.tokens)

    def test_autoresearch_cycle27_selective_consolidation_and_multi_entity(self) -> None:
        from fractions import Fraction
        from concept.quantitative.engine import eval_math_expr
        from concept.quantitative.selective_synth import (
            ContextualStrategyStore,
            build_descriptor_index,
            consolidate_library,
            synthesize_selective,
        )
        from concept.tokens.anti_unify import ExprNode, ParamVar
        from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary
        from concept.world.knowledge_engine import ExactQty, MultiDomainKnowledgeEngine, PrincipleInput, PrincipleSpec

        # 1. Consolidation collapses proven alpha/commutative duplicates while keeping distinct semantic roles
        lib = CognitiveTokenLibrary()
        lib.register(CognitiveToken("tok:a1", ExprNode("ADD", (ParamVar("x", "number"), ParamVar("y", "number"))), ("x", "y"), provenance="math", dependencies=("prim:math.add",)))
        lib.register(CognitiveToken("tok:a2", ExprNode("ADD", (ParamVar("b", "number"), ParamVar("a", "number"))), ("a", "b"), provenance="math", dependencies=("prim:math.add",)))
        lib.register(CognitiveToken("tok:pwr", ExprNode("MUL", (ParamVar("v", "number"), ParamVar("i", "number"))), ("v", "i"), provenance="electricity", dependencies=("prim:math.mul",)))
        lib.register(CognitiveToken("tok:area", ExprNode("MUL", (ParamVar("w", "number"), ParamVar("h", "number"))), ("w", "h"), provenance="geometry", dependencies=("prim:math.mul",)))
        lib.register(CognitiveToken("tok:call", ExprNode("CALL", ("tok:a2", ParamVar("x", "number"), ParamVar("y", "number"))), ("x", "y"), provenance="math", dependencies=("tok:a2",)))
        canon, rep = consolidate_library(lib, preserve_distinct_roles=True)
        self.assertEqual(len(rep.removed_duplicates), 1)
        self.assertEqual(len(rep.preserved_semantic_roles), 1)
        self.assertEqual(rep.integrity_issues, [])
        self.assertEqual(eval_math_expr(ExprNode("CALL", ("tok:call", Fraction(3), Fraction(4))), {}, canon), Fraction(7))

        # 2. Selective synthesis tracks runtime prim/CALL executions & respects single budget
        slib = CognitiveTokenLibrary()
        slib.register(CognitiveToken("tok:ratio", ExprNode("DIV", (ParamVar("a", "number"), ParamVar("b", "number"))), ("a", "b"), provenance="math", dependencies=("prim:math.div",)))
        descs, _ = build_descriptor_index(slib)
        demos = [({"x": 4, "y": 2}, 4), ({"x": 6, "y": 3}, 4), ({"x": 5, "y": 2}, 5)]
        res = synthesize_selective(demos, var_names=("x", "y"), token_lib=slib, descriptors=descs, mode="adaptive_selective", max_depth=2, max_candidates=250)
        self.assertIsNotNone(res.expr)
        self.assertGreater(res.prim_executions, 0)
        self.assertLessEqual(res.candidates_evaluated, 250)
        strat = ContextualStrategyStore()
        strat.record_outcome(res.problem_descriptor.context_tag, res.active_tokens, res.used_tokens, True, res.expr)
        self.assertEqual(strat.episodes_recorded, 1)

        # 3. Multi-entity agg distinguishes incomplete ('unknown') from proven negative ('derived' False)
        eng = MultiDomainKnowledgeEngine()
        eng.add_entity("P1", {"ok": ExactQty(True, "bool")})
        eng.add_entity("P2", {"ok": ExactQty(False, "bool", status="unknown")})
        eng.add_entity("ASM", {})
        eng.add_relation("ASM", "part", "P1")
        eng.add_relation("ASM", "part", "P2")
        self.assertEqual(eng.query_related_agg("ASM", "part", "ok", "all_eq", expected=True)["status"], "unknown")
        self.assertEqual(eng.query_related_agg("ASM", "part", "ok", "count")["value"], 2)

        # 4. Missing condition operand fails closed (no silent bypass!)
        eng.register_principle(PrincipleSpec(
            "pr:miss", "audit", "miss_out", "bool",
            (PrincipleInput("ok", "bool"),),
            conditions=(("never_provided", "==true"),),
            kind="qualitative", qual_output_value=True,
        ))
        self.assertEqual(eng.query("P1", "miss_out").status, "unsupported_condition")

    def test_autoresearch_cycle31_canonical_dag_and_recent_reserve(self) -> None:
        from fractions import Fraction
        from concept.benchmarks.cycle29_tasks import X, op
        from concept.tokens.canonical_dag import pack_recursive_library, verify_dag_roundtrip
        from concept.tokens.canonical_storage import sizes
        from concept.tokens.recursive_library import RecursiveLibrary, scope_math

        # 1. Canonical DAG achieves massive lossless reduction on repeated sources
        g = RecursiveLibrary()
        body = scope_math(op("ADD", op("MUL", X, 2), 3))
        val = [({"x": Fraction(v)}, Fraction(2 * v + 3)) for v in (1, 2, 3)]
        for i in range(40):
            g.add_source(f"s_{i}", body, "number", "src:test", val)
        pkg = pack_recursive_library(g, share_evidence=True, incremental_history=True)
        rt = verify_dag_roundtrip(g, pkg)
        self.assertTrue(rt["ok"])
        self.assertEqual(pkg.stats["unique_nodes"], 5)
        self.assertEqual(pkg.stats["unique_evidences"], 1)
        c30_complete = sizes(g)["complete_bytes"]
        self.assertLess(pkg.stats["complete_bytes"], c30_complete * 0.25)

        # 2. Constructor recent_reserve parameter preserves default & exposes recently promoted tokens
        from concept.tokens.constructive_reasoner import Constructor
        c_def = Constructor(g.lib, g.domains)
        self.assertEqual(c_def.recent_reserve, 0)
        c_res = Constructor(g.lib, g.domains, recent_reserve=8)
        self.assertEqual(c_res.recent_reserve, 8)

    def test_autoresearch_cycle31_1_lossless_canonical_and_integrity(self) -> None:
        from fractions import Fraction
        import json
        from concept.benchmarks.cycle29_tasks import X, op
        from concept.tokens.canonical_dag import SCHEMA_VERSION, pack_recursive_library, unpack_recursive_library, verify_dag_roundtrip
        from concept.tokens.constructive_reasoner import ConsolidatingLearner
        from concept.tokens.recursive_library import RecursiveLibrary, scope_math

        # 1. Runtime hash-consing yields 0 duplicate runtime objects
        g = RecursiveLibrary()
        body = scope_math(op("ADD", op("MUL", X, 2), 3))
        val = [({"x": Fraction(v)}, Fraction(2 * v + 3)) for v in (1, 2, 3)]
        for i in range(10):
            g.add_source(f"s_{i}", body, "number", "src:t", val)
        self.assertEqual(g.runtime_sharing_stats()["duplicate_runtime_objects"], 0)
        self.assertIs(g.sources["s_0"].body, g.sources["s_9"].body)

        # 2. Lossless preservation of custom rich event metadata + learner default v32 serialization
        g.events.append({"kind": "audit_note", "details": {"support": 3, "tags": ["a", "b"], "ok": True}})
        meta = {"events": [{"kind": "promoted", "step": 1}], "seconds": {"search": 0.1}, "costs": {"validation_calls": 2}, "index_seconds": 0.01}
        pkg = pack_recursive_library(g, learner_metadata=meta)
        rt = verify_dag_roundtrip(g, pkg, learner_metadata=meta)
        self.assertTrue(rt["ok"])
        self.assertTrue(rt["reserialize_stable"])

        learner = ConsolidatingLearner(g)
        txt = learner.serialize()
        self.assertEqual(json.loads(txt)["v"], SCHEMA_VERSION)
        restored = ConsolidatingLearner.restore(txt)
        self.assertEqual(restored.graph.events[-1]["details"]["tags"], ["a", "b"])
        self.assertEqual(restored.graph.runtime_sharing_stats()["duplicate_runtime_objects"], 0)

        # 3. Integrity rejections: bad schema, cyclic node, out-of-bounds node & string index
        bad_schema = dict(pkg.payload, v=999)
        with self.assertRaises(ValueError):
            unpack_recursive_library(bad_schema)
        bad_idx = json.loads(pkg.to_json())
        bad_idx["r"][0][1] = 999999
        with self.assertRaises(ValueError):
            unpack_recursive_library(bad_idx)
        bad_cycle = json.loads(pkg.to_json())
        bad_cycle["n"].append([0, len(bad_cycle["n"])])  # self-cycle!
        bad_cycle["r"][0][1] = len(bad_cycle["n"]) - 1
        with self.assertRaises(ValueError):
            unpack_recursive_library(bad_cycle)
        bad_ev = json.loads(pkg.to_json())
        bad_ev["r"][0][6] = 999999
        with self.assertRaises(ValueError):
            unpack_recursive_library(bad_ev)

    def test_autoresearch_cycle32_recursive_compose_and_inverse(self) -> None:
        from fractions import Fraction
        from concept.benchmarks.cycle29_tasks import X, op
        from concept.quantitative.engine import eval_math_expr
        from concept.tokens.canonical_dag import pack_recursive_library, unpack_recursive_library, verify_dag_roundtrip
        from concept.tokens.cognitive_token_lib import CognitiveToken
        from concept.tokens.constructive_reasoner import Constructor, Work
        from concept.tokens.recursive_library import RecursiveLibrary, scope_math

        # 1. Derived exact linear inversion solves g(f(x)) = (2x+3)^2 via nested CALL('tok:f', CALL('tok:f', ...))!
        g = RecursiveLibrary()
        f_tpl = g.intern(scope_math(op("ADD", op("MUL", X, 2), 3)))
        g.lib.register(CognitiveToken("tok:f", f_tpl, ("x",), "acquired", dependencies=("prim:math.add", "prim:math.mul"), epistemic_status="validated", validation_count=3))
        g.domains["tok:f"] = "number"
        g.record_acquisition("tok:f")
        demos = [({"x": Fraction(v)}, Fraction((2 * v + 3) ** 2)) for v in (1, 2, 3, 4)]
        c = Constructor(g.lib, g.domains, acquisition_order=g.acquisition_order, recursive_compose=True, backward_acquired=True)
        expr, _ = c.solve(demos, ("x",), "number", Work(1200, 100000))
        self.assertIsNotNone(expr)
        calls = []
        for v in (5, 7):
            self.assertEqual(eval_math_expr(expr, {"x": Fraction(v)}, g.lib, _on_call=calls.append), Fraction((2 * v + 3) ** 2))
        self.assertIn("tok:f", calls)

        # 2. Nonempty journal + undo + stable acquisition chronology across v32 save/restore
        gl = RecursiveLibrary()
        for i in range(6):
            inner = scope_math(op("MUL", op("ADD", op("MUL", X, 2), 3), op("ADD", op("MUL", X, 2), 3)))
            body = scope_math(op("ADD", inner, 2 + i))
            val = [({"x": Fraction(v)}, Fraction((2 * v + 3) ** 2 + 2 + i)) for v in (1, 2, 3)]
            gl.add_source(f"s_{i}", body, "number", "src:f", val)
        self.assertEqual(len(gl.factor(min_support=3, max_new=1)["promoted"]), 1)
        self.assertGreaterEqual(len(gl.journal), 1)
        self.assertEqual(gl.runtime_sharing_stats()["duplicate_runtime_objects"], 0)
        pkg = pack_recursive_library(gl)
        self.assertTrue(verify_dag_roundtrip(gl, pkg)["ok"])
        rest = unpack_recursive_library(pkg.payload)
        self.assertEqual(rest.acquisition_order, gl.acquisition_order)
        self.assertTrue(rest.undo())
        self.assertEqual(rest.execute("s_0", {"x": Fraction(5)}), Fraction(171))

    def test_autoresearch_cycle33_unified_scheduler(self) -> None:
        from fractions import Fraction
        from concept.benchmarks.cycle29_tasks import X, Y, op
        from concept.quantitative.engine import eval_math_expr
        from concept.tokens.cognitive_token_lib import CognitiveToken
        from concept.tokens.constructive_reasoner import Work
        from concept.tokens.recursive_library import RecursiveLibrary, scope_math
        from concept.tokens.unified_scheduler import UnifiedScheduler, expanded_op_cost

        lib = RecursiveLibrary()
        f_tpl = lib.intern(scope_math(op("ADD", op("MUL", X, 2), 3)))
        g_tpl = lib.intern(scope_math(op("MUL", X, X)))
        lib.lib.register(CognitiveToken("tok:f", f_tpl, ("x",), "acquired", dependencies=("prim:math.add", "prim:math.mul"), epistemic_status="validated", validation_count=3))
        lib.lib.register(CognitiveToken("tok:g", g_tpl, ("x",), "acquired", dependencies=("prim:math.mul",), epistemic_status="validated", validation_count=3))
        for tid in ("tok:f", "tok:g"):
            lib.domains[tid] = "number"
            lib.record_acquisition(tid)

        # Expanded cost accurately charges nested CALL bodies
        self.assertGreater(expanded_op_cost(op("CALL", "tok:f", X), lib.lib), 1)

        # Fixed-interleave scheduler discovers true acquired-to-acquired g(f(x)) and f(g(x))!
        demos_fg = [({"x": Fraction(v)}, Fraction(2 * (v ** 2) + 3)) for v in (1, 2, 3, 4)]
        sched = UnifiedScheduler(lib.lib, lib.domains, policy="fixed_interleave", acquisition_order=lib.acquisition_order)
        expr, m = sched.solve(demos_fg, ("x",), "number", Work(300, 50000))
        self.assertIsNotNone(expr)
        self.assertTrue(m.solved)
        self.assertTrue(m.acquired_to_acquired)
        self.assertGreater(m.queue_peak, 0)
        self.assertEqual(eval_math_expr(expr, {"x": Fraction(6)}, lib.lib), Fraction(75))

    def test_autoresearch_cycle34_bidirectional_determinism_and_constraints(self) -> None:
        from fractions import Fraction
        from concept.benchmarks.cycle29_tasks import X, op
        from concept.quantitative.engine import eval_math_expr
        from concept.tokens.cognitive_token_lib import CognitiveToken
        from concept.tokens.constructive_reasoner import Work
        from concept.tokens.recursive_library import RecursiveLibrary, scope_math
        from concept.tokens.unified_scheduler import UnifiedScheduler

        lib = RecursiveLibrary()
        f_tpl = lib.intern(scope_math(op("ADD", op("MUL", X, 2), 3)))
        lib.lib.register(CognitiveToken("tok:f", f_tpl, ("x",), "acquired", dependencies=("prim:math.add", "prim:math.mul"), epistemic_status="validated", validation_count=3))
        lib.domains["tok:f"] = "number"
        lib.record_acquisition("tok:f")

        # 1. Deterministic reproducibility across repeated runs (zero `id()` dependence!)
        demos = [({"x": Fraction(v)}, Fraction((2 * v + 3) ** 2)) for v in (1, 2, 3, 4)]
        e1, m1 = UnifiedScheduler(lib.lib, lib.domains, policy="bidirectional", acquisition_order=lib.acquisition_order).solve(demos, ("x",), "number", Work(600, 100000))
        e2, m2 = UnifiedScheduler(lib.lib, lib.domains, policy="bidirectional", acquisition_order=lib.acquisition_order).solve(demos, ("x",), "number", Work(600, 100000))
        self.assertEqual(e1, e2)
        self.assertEqual(m1.candidates_evaluated, m2.candidates_evaluated)
        self.assertEqual(m1.meet_in_middle_hits, m2.meet_in_middle_hits)
        self.assertEqual(m1.constraints_pruned, m2.constraints_pruned)
        self.assertIsNotNone(e1)
        self.assertGreaterEqual(m1.meet_in_middle_hits, 1)
        self.assertGreater(m1.constraints_pruned, 0)
        self.assertEqual(eval_math_expr(e1, {"x": Fraction(6)}, lib.lib), Fraction(225))

    def test_autoresearch_cycle35_compounding_and_boolean_chain(self) -> None:
        from concept.benchmarks.autoresearch_cycle35 import run_compounding_chain
        from concept.tokens.lineage import LineageRecord, LineageTracker

        # 1. Lineage tracker computes accurate causal chain depth
        tr = LineageTracker()
        tr.record(LineageRecord("tok:a", "t_a", 1, 10, 0.1, [], []))
        tr.record(LineageRecord("tok:b", "t_b", 2, 20, 0.2, ["tok:a"], ["tok:a"]))
        tr.record(LineageRecord("tok:c", "t_c", 3, 15, 0.1, ["tok:b"], ["tok:b"]))
        self.assertEqual(tr.chain_depth("tok:c"), 3)
        self.assertEqual(tr.records["tok:a"].enabled_acquisitions, ["tok:b"])

        # 2. Full 4-stage compounding chain (A,B -> C -> D,M -> 2D) verifies end-to-end!
        res = run_compounding_chain()
        self.assertTrue(res["compounding_chain_verified"])
        self.assertGreaterEqual(res["max_lineage_chain_depth"], 3)
        self.assertTrue(res["stage_checks"]["stage2_C_enabled_by_AB"])
        self.assertTrue(res["stage_checks"]["stage3_D_enabled_by_C"])
        self.assertTrue(res["stage_checks"]["stage3_M_enabled_by_C"])
        self.assertTrue(res["stage_checks"]["stage4_2D_enabled_by_D"])

    def test_autoresearch_cycle36_generalized_residual_join(self) -> None:
        from fractions import Fraction
        from concept.benchmarks.cycle29_tasks import X, op
        from concept.tokens.cognitive_token_lib import CognitiveToken
        from concept.tokens.constructive_reasoner import ConsolidatingLearner, Work
        from concept.tokens.recursive_library import RecursiveLibrary, run_expression, scope_math
        from concept.tokens.unified_scheduler import UnifiedScheduler

        # 1. Boolean generalized residual join solves (a ^ b) & ~c in <100 evals (was 889!)
        b2 = [{"a": a, "b": b} for a in (False, True) for b in (False, True)]
        xor_d = [(e, e["a"] ^ e["b"]) for e in b2]
        b3 = [{"a": a, "b": b, "c": c} for a in (False, True) for b in (False, True) for c in (False, True)]
        t_and_not = [(e, (e["a"] ^ e["b"]) and (not e["c"])) for e in b3]
        lr = ConsolidatingLearner()
        xe, _ = UnifiedScheduler(lr.graph.lib, lr.graph.domains, policy="bidirectional", residual_join=True).solve(xor_d, ("a", "b"), "logic", Work(400, 100000))
        self.assertIsNotNone(xe)
        tid = lr.promote("bool_xor", xe, ("a", "b"), xor_d, "logic")
        self.assertIsNotNone(tid)
        re, rm = UnifiedScheduler(lr.graph.lib, lr.graph.domains, policy="bidirectional", residual_join=True, acquisition_order=lr.graph.acquisition_order).solve(t_and_not, ("a", "b", "c"), "logic", Work(200, 100000))
        self.assertIsNotNone(re)
        self.assertLess(rm.candidates_evaluated, 100)
        self.assertIn(tid, rm.acquired_calls_used)
        self.assertTrue(all(run_expression(re, e, lr.graph.lib, "logic") == y for e, y in t_and_not))

        # 2. Numeric residual join solves intermediate objective under tight budget
        nl = RecursiveLibrary()
        f_tpl = nl.intern(scope_math(op("ADD", op("MUL", X, 2), 3)))
        nl.lib.register(CognitiveToken("tok:f", f_tpl, ("x",), "acquired", dependencies=("prim:math.add", "prim:math.mul"), epistemic_status="validated", validation_count=3))
        nl.domains["tok:f"] = "number"
        nl.record_acquisition("tok:f")
        demos = [({"x": Fraction(v)}, Fraction((2 * v + 3) ** 2 + 2)) for v in (-1, 0, 1, 2)]
        ne, nm = UnifiedScheduler(nl.lib, nl.domains, policy="bidirectional", residual_join=True, acquisition_order=nl.acquisition_order).solve(demos, ("x",), "number", Work(200, 100000))
        self.assertIsNotNone(ne)
        self.assertGreaterEqual(nm.meet_in_middle_hits, 1)

    def test_autoresearch_cycle37_hybrid_guidance_and_deep_linear(self) -> None:
        from fractions import Fraction
        from concept.benchmarks.cycle29_tasks import X, op
        from concept.tokens.abstraction import Linear, linear_form
        from concept.tokens.cognitive_token_lib import CognitiveToken
        from concept.tokens.constructive_reasoner import Work
        from concept.tokens.recursive_library import RecursiveLibrary, scope_math
        from concept.tokens.unified_scheduler import UnifiedScheduler

        # 1. `linear_form` no longer hits artificial depth=20 ceiling (aligned to max_depth=64!)
        g = RecursiveLibrary()
        cur_tid = None
        for i in range(25):
            tpl = scope_math(op("ADD", X, 1)) if cur_tid is None else scope_math(op("CALL", cur_tid, X))
            tid = f"tok:lin_{i}"
            g.lib.register(CognitiveToken(tid, tpl, ("x",), "test", dependencies=((cur_tid,) if cur_tid else ()), epistemic_status="validated", validation_count=2))
            g.domains[tid] = "number"
            cur_tid = tid
        lf = linear_form(g.lib.tokens[cur_tid].template, {"x": Linear(Fraction(0), (Fraction(1),))}, 1, g.lib)
        self.assertEqual(lf.constant, Fraction(1))

        # 2. `hybrid_guided` integrates exact constraints + residual join + statistical guidance
        demos = [({"x": Fraction(v)}, Fraction((2 * v + 3) * v + 2)) for v in (-1, 0, 1, 2)]
        stats = {"ADD": [10, 10], "MUL": [9, 10]}
        expr, m = UnifiedScheduler(policy="hybrid_guided", residual_join=True, op_stats=stats).solve(demos, ("x",), "number", Work(400, 100000))
        self.assertIsNotNone(expr)
        self.assertTrue(m.solved)

    def test_autoresearch_cycle38_diversity_and_stat_fix(self) -> None:
        from fractions import Fraction
        from concept.benchmarks.cycle29_tasks import X, op
        from concept.tokens.cognitive_token_lib import CognitiveToken
        from concept.tokens.constructive_reasoner import ConsolidatingLearner, Work
        from concept.tokens.recursive_library import scope_math
        from concept.tokens.unified_scheduler import UnifiedScheduler

        # 1. Statistical bonus uses [successes, failures] semantics strictly bounded in (0, 1)
        sc = UnifiedScheduler(policy="hybrid_guided", op_stats={"ALL_OK": [10, 0], "ALL_FAIL": [0, 10], "MIXED": [5, 5], "ZERO": [0, 0]})
        self.assertEqual(sc._stat_bonus("ZERO"), 0)
        self.assertLess(sc._stat_bonus("ALL_OK"), sc._stat_bonus("MIXED"))
        self.assertLess(sc._stat_bonus("MIXED"), sc._stat_bonus("ALL_FAIL"))

        # 2. General diversity activation recovers buried quadratic under 299 affine distractors (SAME width!)
        demos = [({"x": Fraction(v)}, Fraction((2 * v + 3) ** 2 + 2)) for v in (-1, 0, 1, 2)]
        lr = ConsolidatingLearner()
        rel_tpl = lr.graph.intern(scope_math(op("MUL", op("ADD", op("MUL", X, 2), 3), op("ADD", op("MUL", X, 2), 3))))
        lr.graph.lib.register(CognitiveToken("tok:rel_sq_aff", rel_tpl, ("x",), "acquired", dependencies=("prim:math.add", "prim:math.mul"), epistemic_status="validated", validation_count=3))
        lr.graph.domains["tok:rel_sq_aff"] = "number"
        lr.graph.record_acquisition("tok:rel_sq_aff")
        for i in range(299):
            dt = lr.graph.intern(scope_math(op("ADD", op("MUL", X, 10 + i), 7 + (i % 13))))
            tid = f"tok:dist_{i}"
            lr.graph.lib.register(CognitiveToken(tid, dt, ("x",), "distractor", dependencies=("prim:math.add", "prim:math.mul"), epistemic_status="validated", validation_count=2))
            lr.graph.domains[tid] = "number"
            lr.graph.record_acquisition(tid)
        lr.refresh()
        expr, m = UnifiedScheduler(lr.graph.lib, lr.graph.domains, policy="bidirectional", index=lr.index, recent_reserve=8, acquisition_order=lr.graph.acquisition_order, residual_join=True, diversity_activation=True).solve(demos, ("x",), "number", Work(400, 100000))
        self.assertIsNotNone(expr)
        self.assertLess(m.candidates_evaluated, 20)
        self.assertIn("tok:rel_sq_aff", m.acquired_calls_used)

    def test_autoresearch_cycle39_incremental_depth32_and_memo(self) -> None:
        from concept.benchmarks.autoresearch_cycle39 import _run_persistent_chain, run_memo_differential
        from concept.tokens.canonical_dag import SCHEMA_VERSION

        # 1. Differential parity & fresh-memo mutation isolation across arithmetic/fractions/errors
        diff = run_memo_differential()
        self.assertTrue(diff["ok"])
        self.assertEqual(diff["mismatches"], 0)
        self.assertTrue(diff["fresh_memo_isolation_verified"])

        # 2. Full persistent depth-24 acquisition + schema v32 restore + continued learning
        #    (previously timed out at depth 21 due to O(2^depth) expand() calls!)
        res = _run_persistent_chain(
            2, 3, 24,
            memoize_calls=True,
            incremental=True,
            eval_max_depth=128,
            stage_timeout_s=5,
            recent_first=True,
        )
        self.assertTrue(res["completed"])
        self.assertEqual(res["stages_registered"], 24)
        self.assertEqual(res["schema_version"], SCHEMA_VERSION)
        self.assertTrue(res["restored_ok"])
        self.assertEqual(res["restored_verified"], 24)
        self.assertTrue(res["continued_learning_ok"])
        self.assertLess(res["total_promo_ms"], 500.0)

    def test_autoresearch_cycle40_goal_complement_and_higher_order(self) -> None:
        from concept.benchmarks.autoresearch_cycle40 import run_branching_dag, run_higher_order_tournament
        from concept.tokens.canonical_dag import SCHEMA_VERSION

        # 1. Autonomous discovery, schema v32 persistence, selection & binding across 4 HO patterns
        ho = run_higher_order_tournament()
        self.assertEqual(ho["discovered_count"], 4)
        self.assertEqual(ho["schema_version"], SCHEMA_VERSION)
        self.assertTrue(ho["all_4_autonomous_ok"])
        for row in ho["rows"]:
            self.assertTrue(row["F_unified_scheduler_ho"]["ok"])

        # 2. Multi-generation branching DAG with zero recency prior + causal ablations + restore
        dag = run_branching_dag()
        self.assertTrue(dag["persistence"]["all_9_verified_after_restore"])
        self.assertTrue(dag["causal_ablations_H"]["complete"]["ok"])
        self.assertFalse(dag["causal_ablations_H"]["fresh"]["ok"])
        self.assertFalse(dag["causal_ablations_H"]["without_A"]["ok"])
        self.assertFalse(dag["causal_ablations_H"]["without_both"]["ok"])
        self.assertLess(
            dag["causal_ablations_H"]["complete"]["evals"],
            dag["causal_ablations_H"]["without_G"]["evals"],
        )

    def test_autoresearch_cycle41_property_index_accounting_and_anti_unify(self) -> None:
        from concept.benchmarks.autoresearch_cycle41 import (
            run_clean_pre_acq_ablations,
            run_higher_order_audit,
        )
        from concept.tokens.anti_unify import ExprNode as E
        from concept.tokens.higher_order import anti_unify_higher_order
        from concept.tokens.property_index import derive_exact_poly

        # 1. Exact symbolic polynomial derivation rejects division
        self.assertIsNotNone(derive_exact_poly(E("MUL", (E("ADD", (E("VAR", ("x",)), 1)), E("ADD", (E("VAR", ("x",)), 1)))), "x"))
        self.assertIsNone(derive_exact_poly(E("DIV", (1, E("ADD", (E("VAR", ("x",)), 2)))), "x"))

        # 2. Recursive typed anti-unification generalizes novel shapes & preserves repeated callables
        e1 = E("ADD", (E("CALL", ("tok:A", E("VAR", ("x",)))), E("MUL", (E("CALL", ("tok:B", E("VAR", ("x",)))), 2))))
        e2 = E("ADD", (E("CALL", ("tok:C", E("VAR", ("x",)))), E("MUL", (E("CALL", ("tok:D", E("VAR", ("x",)))), 2))))
        au = anti_unify_higher_order(e1, e2)
        self.assertIsNotNone(au)
        self.assertEqual(au[0].pretty(), "ADD(INVOKE(?operation_0, VAR('x')), MUL(INVOKE(?operation_1, VAR('x')), 2))")

        # 3. Higher-order binding charges real ops & scheduled compose_self actually executes HO token
        audit = run_higher_order_audit()
        self.assertTrue(audit["recursive_anti_unify_repeated_callable_ok"])
        self.assertTrue(audit["all_nonzero_ops"])
        self.assertTrue(any(r["scheduled_ho"]["ho_actually_used"] for r in audit["rows"]))

        # 4. Clean pre-acquisition causal ablation (zero H/I contamination)
        abl = run_clean_pre_acq_ablations()["ablations"]
        self.assertTrue(abl["complete"]["ok"])
        self.assertFalse(abl["fresh"]["ok"])
        self.assertFalse(abl["without_A"]["ok"])
        self.assertLess(abl["complete"]["evals"], abl["without_G"]["evals"])

    def test_autoresearch_cycle42_poly_fix_exclusion_and_indexed_ho(self) -> None:
        from concept.benchmarks.autoresearch_cycle42 import (
            run_indexed_ho_tournament,
            run_operational_recursive_abstraction,
            run_poly_composition_audit,
            run_transitive_exclusion_test,
        )

        # 1. Repeated-coefficient polynomial composition overflow rejected
        self.assertTrue(run_poly_composition_audit()["ok"])

        # 2. Transitive exclusion enforced through property index & scheduler
        self.assertTrue(run_transitive_exclusion_test()["ok"])

        # 3. Indexed higher-order binding resolves F(x)+G(x) with far fewer ops than eager bank
        ho_t = run_indexed_ho_tournament()["results"]
        self.assertTrue(ho_t["indexed_ho_cycle42"]["ok"])
        self.assertEqual(ho_t["indexed_ho_cycle42"]["method"], "recursive_req_propagation")
        self.assertLess(ho_t["indexed_ho_cycle42"]["evals"], ho_t["eager_bank_no_index"]["evals"])

        # 4. Operational recursive anti-unification discovers, persists & executes weighted F(x)+2*G(x)
        rec = run_operational_recursive_abstraction()
        self.assertTrue(rec["ok"])
        self.assertTrue(rec["novel_pairing_verified"])

    def test_autoresearch_cycle43_autonomous_ho_and_weighted_binding(self) -> None:
        from concept.benchmarks.autoresearch_cycle43 import (
            run_end_to_end_autonomous_ho_pathway,
            run_generalized_indexed_ho,
            run_strengthened_exclusion,
        )

        # 1. End-to-end autonomous HO discovery, pre-target ablation, promotion & v32 restore
        e2e = run_end_to_end_autonomous_ho_pathway()
        self.assertTrue(e2e["all_gates_ok"])
        self.assertEqual(len(e2e["ho_tokens_emerged"]), 1)
        self.assertTrue(e2e["stage3_T1_ablations"]["complete_ho"]["ho_used"])
        self.assertLess(
            e2e["stage3_T1_ablations"]["complete_ho"]["ops"],
            e2e["stage3_T1_ablations"]["without_H"]["ops"],
        )
        self.assertTrue(e2e["persistence"]["restored_ok"])

        # 2. Generalized weighted ADD (F+2G) & operator-specific SUB (F-G) indexed HO binding
        gen = run_generalized_indexed_ho()
        self.assertTrue(gen["ok"])
        self.assertEqual(gen["weighted_add"]["method"], "recursive_req_propagation")
        self.assertEqual(gen["weighted_add"]["evals"], 1)
        self.assertEqual(gen["operator_specific_sub"]["evals"], 1)

        # 3. Strengthened transitive exclusion: base & wrapper blocked, valid alternative discovered
        ex = run_strengthened_exclusion()
        self.assertTrue(ex["ok"])
        self.assertFalse(ex["used_excluded_or_wrapper"])
        self.assertTrue(ex["used_alt"])

    def test_autoresearch_cycle44_recursive_req_solver(self) -> None:
        from concept.benchmarks.autoresearch_cycle44 import (
            run_astra_2f_minus_3g,
            run_held_out_structures,
            run_requirement_semantics_tests,
        )

        # 1. Astra's unresolved 2F(x)-3G(x) solved via general recursive propagation (zero handler!)
        a = run_astra_2f_minus_3g()
        self.assertTrue(a["ok"])
        self.assertEqual(a["method"], "recursive_req_propagation")
        self.assertEqual(a["evals"], 1)

        # 2. Five arbitrary held-out structures (including 3-callable nested trees) all solved in 1 eval!
        h = run_held_out_structures()
        self.assertTrue(h["all_ok"])
        for row in h["rows"]:
            self.assertEqual(row["method"], "recursive_req_propagation")
            self.assertEqual(row["evals"], 1)

        # 3. Boolean partial/ambiguous/contradictory requirement semantics
        self.assertTrue(run_requirement_semantics_tests()["all_ok"])

    def test_autoresearch_cycle45_contextual_and_nested_req_solver(self) -> None:
        from concept.benchmarks.autoresearch_cycle45 import (
            run_budget_enforcement,
            run_exhaustive_bool_audit,
            run_nested_composition_and_dup_arg,
            run_partial_vec_semantics,
            run_rational_contextual,
        )

        # 1. Non-polynomial rational weighted composition (2/(x+10) - 3/(x+20))
        r1 = run_rational_contextual()
        self.assertTrue(r1["ok"])
        self.assertEqual(r1["method"], "contextual_req_propagation")
        self.assertEqual(r1["evals"], 1)

        # 2. Nested composition F(G(x)) over rational + affine + duplicate-arg consistency
        r2 = run_nested_composition_and_dup_arg()
        self.assertTrue(r2["ok"])
        self.assertTrue(r2["dup_inconsistent_rejected"])

        # 3. Partial UNCONSTRAINED / contradiction vector inverse semantics
        self.assertTrue(run_partial_vec_semantics()["all_ok"])

        # 4. Strict symbolic budget enforcement
        self.assertTrue(run_budget_enforcement()["ok"])

        # 5. Exhaustive Boolean truth-table audit (38 cases)
        self.assertTrue(run_exhaustive_bool_audit()["ok"])

    def test_autoresearch_cycle46_unified_engine(self) -> None:
        from concept.benchmarks.autoresearch_cycle46 import (
            run_domain_isolation_trace,
            run_live_dup_arg_pruning,
            run_nonzero_and_length_checks,
            run_unified_mixed_evidence,
        )

        # 1. Ordinary entry point seamlessly transitions poly -> vector on mixed poly + rational task
        m = run_unified_mixed_evidence()
        self.assertTrue(m["ok"])
        self.assertEqual(m["backend"], "vector")
        self.assertEqual(m["evals"], 1)

        # 2. Progressive candidate-domain isolation narrows 25 -> 1
        d = run_domain_isolation_trace()
        self.assertTrue(d["ok"])
        self.assertTrue(d["narrowed_to_one"])

        # 3. Live duplicate-argument consistency pruning fires & rejects x^2 on odd target
        p = run_live_dup_arg_pruning()
        self.assertTrue(p["ok"])
        self.assertGreater(p["dup_arg_pruned"], 0)

        # 4. NONZERO domain restriction & explicit vector-length validation
        self.assertTrue(run_nonzero_and_length_checks()["all_ok"])

    def test_autoresearch_cycle47_coupled_ho_causal_win(self) -> None:
        from concept.benchmarks.autoresearch_cycle47 import (
            run_coupled_ho_causal_tournament,
            run_nonzero_and_boundary_checks,
        )

        # 1. Matched ordinary-entry-point causal HO win on F(G(x))+G(F(x)) and F(G(x))-F(x)
        t = run_coupled_ho_causal_tournament()["tasks"]
        recip = t[0]["arms"]
        self.assertTrue(recip["B_scheduler_with_H"]["ok"])
        self.assertTrue(recip["B_scheduler_with_H"]["executed_H"])
        self.assertLess(recip["B_scheduler_with_H"]["ops"], recip["A_scheduler_without_H"]["ops"])

        rep_outer = t[1]["arms"]
        self.assertTrue(rep_outer["A_scheduler_without_H"]["ok"])
        self.assertTrue(rep_outer["B_scheduler_with_H"]["ok"])
        self.assertTrue(rep_outer["B_scheduler_with_H"]["executed_H"])
        self.assertLess(rep_outer["B_scheduler_with_H"]["ops"], rep_outer["A_scheduler_without_H"]["ops"])

        # 2. NONZERO propagation through MUL/DIV & anchor boundary
        self.assertTrue(run_nonzero_and_boundary_checks()["all_ok"])

    def test_autoresearch_cycle48_min_support_and_compilation(self) -> None:
        from concept.benchmarks.autoresearch_cycle48 import (
            run_compilation_audit,
            run_min_support_audit,
        )

        # 1. Abstraction-specific min_support rejects bucket inflation & duplicates, accepts 3 distinct
        self.assertTrue(run_min_support_audit()["ok"])

        # 2. Verified compilation matches HO execution (incl. div_by_zero) and refuses excluded tokens
        comp = run_compilation_audit()
        self.assertTrue(comp["ok"])
        self.assertTrue(comp["excluded_refused"])
        self.assertEqual(comp["parity_poly"]["mismatches"], 0)
        self.assertEqual(comp["parity_rat_with_div0"]["mismatches"], 0)

    def test_autoresearch_cycle48_1_autonomous_loop_and_error_parity(self) -> None:
        from concept.benchmarks.autoresearch_cycle48_1 import (
            run_autonomous_loop_audit,
            run_compile_error_reason_audit,
        )

        # 1. Exact MathError.reason parity on compiled HO rational/affine composition
        ca = run_compile_error_reason_audit()
        self.assertTrue(ca["ok"])
        self.assertEqual(ca["parity"]["mismatches"], 0)
        self.assertGreaterEqual(ca["parity"]["error_cases"], 2)

        # 2. Uncontaminated autonomous loop (Gates 1, 2 solved, 3 auto-emerged, 7 persisted)
        #    Note: NO noisy wall-clock assertions!
        loop = run_autonomous_loop_audit()
        self.assertTrue(loop["gate1_foundations"]["passed"])
        self.assertTrue(all(v["solved"] for v in loop["gate2_supporting_structures"].values()))
        self.assertTrue(loop["gate3_auto_abstraction"]["emerged"])
        self.assertTrue(loop["gate7_persistence"]["persisted_ok"])

    def test_autoresearch_cycle49_reuse_rational_and_compounding(self) -> None:
        from concept.benchmarks.autoresearch_cycle49 import (
            run_controlled_reuse,
            run_rational_autonomous_bootstrap,
        )

        # 1. Controlled reuse: rep_outer_2 is strictly cheaper WITH rep_outer_1 from same snapshot
        cr = run_controlled_reuse()["results"]
        self.assertTrue(cr["with_rep_outer_1"]["ok"])
        self.assertTrue(cr["with_rep_outer_1"]["used_rep_outer_1"])
        self.assertTrue(cr["without_rep_outer_1"]["ok"])
        self.assertLess(cr["with_rep_outer_1"]["ops"], cr["without_rep_outer_1"]["ops"])

        # 2. Non-collapsing rational autonomous bootstrap: 4/4 foundations, 4/4 compositions, 1 HO emerged
        rb = run_rational_autonomous_bootstrap()
        self.assertEqual(rb["foundations_solved"], 4)
        self.assertEqual(rb["compositions_solved"], 4)
        self.assertGreaterEqual(len(rb["ho_tokens_emerged"]), 1)

    def test_autoresearch_cycle50_distill_and_utility(self) -> None:
        from concept.benchmarks.autoresearch_cycle50 import (
            run_extraction_and_restructure,
            run_utility_confirmation,
        )

        # 1. Autonomous extraction (poly + rational) & transactional rewrite preserved across v32 restore
        ext = run_extraction_and_restructure()
        self.assertTrue(ext["ok"])
        self.assertGreaterEqual(len(ext["poly_candidates"]), 1)
        self.assertGreaterEqual(len(ext["rational_candidates"]), 1)
        self.assertTrue(ext["poly_all_preserved_after_restore"])

        # 2. Counterfactual utility keeps sq, archives dbl, cuts confirmation ops without losing accuracy
        ut = run_utility_confirmation()
        self.assertTrue(ut["ok"])
        self.assertTrue(ut["calibration"]["sq"]["keep_active"])
        self.assertFalse(ut["calibration"]["dbl"]["keep_active"])
        self.assertLess(ut["confirmation"]["utility_pruned"]["ops"], ut["confirmation"]["all_active"]["ops"])

    def test_autoresearch_cycle51_activation_and_alias_persistence(self) -> None:
        from concept.benchmarks.autoresearch_cycle51 import (
            run_activation_tournament,
            run_alias_persistence_audit,
            run_exclusion_separation_audit,
        )

        # 1. Rewritten executable deduplication aliases survive native serialize/restore
        ap = run_alias_persistence_audit()
        self.assertTrue(ap["exact"]["ok"])
        self.assertEqual(ap["exact"]["native_missing_after_restore"], [])
        self.assertTrue(ap["parameterized"]["ok"])
        self.assertEqual(ap["parameterized"]["native_missing_after_restore"], [])

        # 2. Three-way exclusion separation: hard exclude propagates transitively; search deactivation keeps dep executable
        ex = run_exclusion_separation_audit()
        self.assertTrue(ex["parent_blocked_on_hard_exclude"])
        self.assertTrue(ex["parent_used_and_child_executed_when_deactivated"])

        # 3. Resumable in-place expansion recovers rare capability & preserves explored state
        tourn = run_activation_tournament()["summary"]
        e_res = tourn["E_resumable_expand"]
        a_all = tourn["A_all_active"]
        self.assertEqual(e_res["verified"], a_all["verified"])
        self.assertTrue(e_res["rare_shift_ok"])
        self.assertGreater(e_res["expansions"], 0)
        self.assertGreater(e_res["preserved_seen_exprs"], 0)
        self.assertLess(e_res["total_ops"], a_all["total_ops"])

    def test_autoresearch_cycle51_1_integrity_requirements_and_org(self) -> None:
        from concept.benchmarks.autoresearch_cycle51_1 import (
            run_activation_integrity_audit,
            run_cross_domain_check,
            run_org_and_crossover_tournament,
            run_requirement_and_intersection_audit,
        )

        # 1. HO activation leaks sealed, resumable HO reopens, exclusion semantics & stats intact
        ai = run_activation_integrity_audit()
        self.assertTrue(ai["all_ho_leaks_sealed"])
        self.assertTrue(ai["resumable_ho_reopened_ok"])
        self.assertTrue(ai["hard_exclude_blocks_parent"])
        self.assertTrue(ai["search_deactivate_executes_dep"])
        self.assertTrue(ai["stats_present_on_all_exits"])

        # 2. Progressive intersection, coordinate mismatch safety + fallback, incremental add & dedup
        ri = run_requirement_and_intersection_audit()
        self.assertTrue(ri["incremental_add_ok"])
        self.assertTrue(ri["matched_coord_hit"])
        self.assertGreaterEqual(len(ri["matched_trace"]["intersection_trace"]), 4)
        self.assertTrue(ri["mismatch_rejected_honestly"])
        self.assertTrue(ri["mismatch_fallback_recovered"])
        self.assertTrue(ri["dedup_hit"])

        # 3. Passive org strategy acquisition, ID-bound rejection, JSON persistence & cross-domain logic
        oc = run_org_and_crossover_tournament()
        self.assertTrue(oc["training"]["id_bound_rejected_ok"])
        self.assertTrue(oc["training"]["persistence_roundtrip_ok"])
        self.assertGreaterEqual(len(oc["training"]["strategies_learned"]), 1)
        self.assertEqual(oc["crossover"]["32"]["arms"]["D_passive_org"]["verified"], "8/8")
        self.assertLess(oc["crossover"]["32"]["arms"]["D_passive_org"]["ops"], oc["crossover"]["32"]["arms"]["A_all_active"]["ops"])
        self.assertTrue(run_cross_domain_check()["logic_xnor_ok"])

    def test_autoresearch_cycle52_extraction_reconstruction_and_recombination(self) -> None:
        from concept.benchmarks.autoresearch_cycle52 import (
            build_master_intelligence,
            run_extraction_and_compression,
            run_reconstruction_and_demand_retrieval,
            run_specialist_learning_and_recombination,
            run_unified_activation_and_snowball,
        )

        # 1. Master intelligence + held-out org boundary + specialist extraction + invalidation
        master, meta = build_master_intelligence()
        self.assertTrue(meta["org_unverified_rejected"])
        self.assertGreaterEqual(meta["org_strategies"], 1)
        ec = run_extraction_and_compression(master, meta)
        self.assertTrue(ec["posting_invalidation_ok"])
        for sp in ec["specialists"].values():
            self.assertTrue(sp["restore_exec_ok"])
            self.assertTrue(sp["org_persisted_ok"])
        self.assertFalse(ec["compression_curve"][-1]["feasible"])

        # 2. Local reconstruction + demand-driven conceptual retrieval
        rd = run_reconstruction_and_demand_retrieval(master, meta)
        self.assertEqual(rd["local_reconstruction"]["with_org"]["verified"], "3/3")
        self.assertTrue(rd["demand_retrieval"]["found"])
        self.assertTrue(rd["demand_retrieval"]["merged_and_verified"])
        self.assertLess(rd["demand_retrieval"]["package_bytes"], meta["master_bytes"])

        # 3. Independent specialist learning, rollback, conflict preservation, dedup & cross-specialist composition
        rc = run_specialist_learning_and_recombination(master, meta)
        self.assertTrue(rc["master_untouched_during_learning"])
        self.assertTrue(rc["rollback_ok"])
        self.assertTrue(rc["conflict_preserved_ok"])
        self.assertTrue(rc["remerge_a_deduped"])
        self.assertTrue(rc["cross_specialist_composition"]["recombined_master"]["ok"])

        # 4. Unified activation combines direct + org + req_driven cleanly
        us = run_unified_activation_and_snowball(master, meta)["unified_n32"]
        self.assertEqual(us["F_unified_direct_org_req"]["verified"], "8/8")
        self.assertLess(us["F_unified_direct_org_req"]["ops"], us["E_direct_req"]["ops"])

    def test_autoresearch_cycle53_integrity_requirements_and_subtraction(self) -> None:
        from concept.benchmarks.autoresearch_cycle53 import (
            run_integrity_audit,
            run_org_and_subtraction_audit,
            run_requirements_and_coordinates_audit,
        )

        # 1. Semantic merge corruption blocked, equivalent ID remapped, isolation & evidence dedup sealed
        ig = run_integrity_audit()
        self.assertTrue(ig["collision_partial"]["parent_blocked"])
        self.assertTrue(ig["collision_strict_rejected"])
        self.assertTrue(ig["equivalent_remap"]["exact_ok"])
        self.assertFalse(ig["isolation"]["shared_before"])
        self.assertTrue(ig["isolation"]["master_clean_after_mut"])
        self.assertTrue(ig["evidence_policies"]["executable_only_deficit"])
        self.assertTrue(ig["evidence_policies"]["token_only_flagged_deficit"])
        self.assertTrue(ig["evidence_dedup"]["dedup_ok"])
        self.assertTrue(ig["evidence_dedup"]["no_premature_replay_mutation"])
        self.assertTrue(ig["full_lifecycle_ok"])

        # 2. Multi-candidate intersection, waiting wake, bank-versioned inverse dedup & coordinate safety
        rq = run_requirements_and_coordinates_audit()
        self.assertTrue(rq["multi_candidate_intersection"]["non_trivial_ok"])
        self.assertTrue(rq["waiting_wake"]["ok"])
        self.assertTrue(rq["bank_versioned_inverse_dedup"]["after_bank_growth_allowed"])
        self.assertEqual(rq["coordinate_intervention"]["changed_coords_mismatched_idx"]["applicability"]["status"], "coordinate_mismatch")
        self.assertEqual(
            rq["coordinate_intervention"]["changed_coords_aligned_idx"]["ops"],
            rq["coordinate_intervention"]["original_coords"]["ops"],
        )

        # 3. Corrected org causal controls & ungated additive retrieval on 12-task stream
        osub = run_org_and_subtraction_audit()
        self.assertEqual(osub["org_controls"]["frozen_org"]["verified"], "8/8")
        self.assertEqual(osub["stream_subtraction"]["ungated_additive"]["verified"], "12/12")
        self.assertLess(
            osub["stream_subtraction"]["ungated_additive"]["search_ops"],
            osub["stream_subtraction"]["cycle52_gated"]["search_ops"],
        )

    def test_autoresearch_cycle54_hierarchical_and_selective_activation(self) -> None:
        from concept.benchmarks.autoresearch_cycle54 import (
            run_cross_domain_logic_check,
            run_longitudinal_compounding,
            run_scalability_benchmark,
        )
        from concept.tokens.anti_unify import ExprNode as E
        from concept.tokens.hierarchical import (
            ContextualRelevanceStore,
            GoalConditionedActivator,
            HierarchicalStructureStore,
        )

        # 1. Cross-domain Boolean extraction & lossless persistence
        cd = run_cross_domain_logic_check()
        self.assertTrue(cd["roundtrip_ok"])
        self.assertGreaterEqual(cd["extracted_count"], 2)

        # 2. Episode-ID deduplication in ContextualRelevanceStore
        rs = ContextualRelevanceStore()
        self.assertTrue(rs.record_outcome("c1", "k1", contributed=True, episode_id="ep1"))
        self.assertFalse(rs.record_outcome("c1", "k1", contributed=True, episode_id="ep1"))
        self.assertEqual(rs.dedup_events, 1)

        # 3. Sublinear relevance-first scalability retains recall=1.0 across N=100..100,000
        sc = run_scalability_benchmark()
        self.assertEqual(sc["10000"]["recall"], 1.0)
        self.assertEqual(sc["100000"]["recall"], 1.0)
        self.assertLess(sc["100000"]["scan_fraction"], 0.01)

        # 4. Longitudinal 3-wave compounding outperforms fresh baseline
        lc = run_longitudinal_compounding()
        fresh_ok = int(lc["fresh"]["total_ok"].split("/")[0])
        cum_ok = int(lc["cumulative_hier_ctx"]["total_ok"].split("/")[0])
        self.assertGreater(cum_ok, fresh_ok)
        self.assertGreater(lc["cumulative_hier_ctx"]["discoveries_per_1k_work"], lc["fresh"]["discoveries_per_1k_work"])

    def test_autoresearch_cycle55_procedures_alpha_and_interleaving(self) -> None:
        from concept.benchmarks.autoresearch_cycle55 import (
            run_alpha_normalization_audit,
            run_persistence_and_index_profile,
            run_procedures_guards_and_recursion,
            run_scheduling_longitudinal_tournament,
        )

        # 1. Alpha-normalized shape transfer & persistence
        an = run_alpha_normalization_audit()
        self.assertTrue(an["cube_s_eq_cube_a"])
        self.assertTrue(an["sq_distinct_from_prod"])
        self.assertTrue(an["transfer_positive"])
        self.assertTrue(an["persistence_ok"])

        # 2. Autonomous procedure extraction, guard enforcement/revision, selection & recursive held-out check
        pg = run_procedures_guards_and_recursion()
        self.assertTrue(pg["singularity_rejected"])
        self.assertTrue(pg["zero_goal_allowed"])
        self.assertTrue(pg["overrestrictive_guard_revised"])
        self.assertTrue(pg["autonomous_selection_ok"])
        self.assertEqual(pg["recursive_p_add_heldout"], "110/110")
        self.assertEqual(pg["recursive_p_sub_heldout"], "110/110")
        self.assertTrue(pg["persistence_ok"])

        # 3. Lazy index refresh preserves exact execution parity
        ip = run_persistence_and_index_profile()
        self.assertTrue(ip["eager_index"]["parity_ok"])
        self.assertTrue(ip["lazy_index"]["parity_ok"])
        self.assertEqual(ip["lazy_index"]["behavior_index_rebuild_ms"], 0.0)

        # 4. Interleaved scheduling beats stateless & frontloaded on 300-task longitudinal stream
        l300 = run_scheduling_longitudinal_tournament(100, (61, 62, 63))
        self.assertGreaterEqual(l300["C_interleaved_50_50"]["solved"], l300["A_stateless"]["solved"])
        self.assertGreaterEqual(l300["E_interleaved_ctx_alpha"]["solved"], l300["B_frontloaded_hier"]["solved"])

    def test_autoresearch_cycle58_relational_intelligence(self) -> None:
        from concept.benchmarks.autoresearch_cycle58 import (
            run_cross_domain_invariant_audit,
            run_domain_general_diversity_audit,
            run_identical_topology_tournament,
            run_logical_and_causal_audit,
            run_selection_and_quantification_audit,
        )

        # 1. Identical topology, different meaning + leakage check + ablation + dedup
        it = run_identical_topology_tournament()
        self.assertTrue(it["stage1_no_evidence_abstains"])
        self.assertTrue(it["stage3_unseen_transfer"]["all_correct"])
        self.assertTrue(it["stage4_ablation_drop"]["dropped_to_unknown"])
        self.assertTrue(it["stage6_3hop_derived"])
        self.assertTrue(it["evidence_dedup_ok"])

        # 2. Cross-domain shared invariant & unseen domain transfer
        cd = run_cross_domain_invariant_audit()
        self.assertTrue(cd["all_3_positive_grouped_and_2_negatives_excluded"])
        self.assertTrue(cd["boyle_transfer_ok"])
        self.assertTrue(cd["zero_boundary_rejected"])

        # 3. Order-independent quantification & direction-preserving lookup
        sq = run_selection_and_quantification_audit()
        self.assertTrue(sq["order_invariant_quantifiers"])
        self.assertTrue(sq["unique_one_ambiguous"])
        self.assertTrue(sq["role_direction_preserved"])

        # 4. Logical integrity & autonomous causal intervention
        lc = run_logical_and_causal_audit()
        self.assertTrue(lc["logic_integrity_ok"])
        self.assertTrue(lc["causal_underdetermined_detected"])
        self.assertTrue(lc["causal_disjoint_ok"])

        # 5. Domain-general behavioral diversity gain
        dg = run_domain_general_diversity_audit()
        self.assertTrue(dg["strictly_improved"])
        self.assertEqual(dg["behavior_dedup_unique_behaviors"], 96)

    def test_autoresearch_cycle59_recursive_relational_acquisition(self) -> None:
        from concept.benchmarks.autoresearch_cycle59 import (
            run_boolean_utilization_autopsy,
            run_epistemic_integrity_audit,
            run_invariant_synthesis,
            run_recursive_relational_acquisition,
        )

        # 1. Epistemic integrity fix (refuted universal != universal negation, contradictory detected)
        ei = run_epistemic_integrity_audit()
        self.assertTrue(ei["all_passed"])

        # 2. Pure ExprNode relational synthesis & 5-seed autonomous selection beating primitive search
        rr = run_recursive_relational_acquisition()
        self.assertEqual(rr["gen1_synthesized_property"], "SUBSET(COMP(REL('R'), REL('R')), REL('R'))")
        self.assertEqual(rr["heldout_200_pos_passed"], "200/200")
        self.assertEqual(rr["heldout_200_neg_rejected"], "200/200")
        self.assertEqual(rr["arms"]["A_no_prop_ablation"]["ok_seeds"], 0)
        self.assertEqual(rr["arms"]["E_autonomous_req_select"]["ok_seeds"], 5)
        self.assertLess(
            rr["arms"]["E_autonomous_req_select"]["target_exams"] + rr["arms"]["E_autonomous_req_select"]["source_exams"],
            rr["arms"]["F_wider_primitive_B"]["target_exams"],
        )

        # 3. Autonomous invariant synthesis without supplied templates
        inv = run_invariant_synthesis()
        self.assertEqual(inv["inv_k_over_x"]["invariant"], "MUL(VAR('x'), VAR('y'))")
        self.assertTrue(inv["inv_k_over_x"]["holds_on_unseen_point"])
        self.assertEqual(inv["inv_k_over_x_minus_x"]["invariant"], "MUL(VAR('x'), ADD(VAR('x'), VAR('y')))")
        self.assertTrue(inv["inv_k_over_x_minus_x"]["holds_on_unseen_point"])

        # 4. Boolean diversity autopsy matches expected ordering
        ba = run_boolean_utilization_autopsy()
        self.assertGreater(ba["behavior_dedup_96"]["unique_funcs"], ba["raw_96"]["unique_funcs"])
        self.assertEqual(ba["wider_raw_200"]["direct_hit_30"], 30)

    def test_autoresearch_cycle60_unified_lifecycle_and_integrity(self) -> None:
        from concept.benchmarks.autoresearch_cycle60 import (
            run_end_to_end_lifecycle,
            run_production_defects_and_perf,
        )

        # Deterministic integrity & exact graph-invalidation counts (no wall-clock assertions)
        pd = run_production_defects_and_perf()
        self.assertTrue(pd["derivation_cache_immutable"])
        self.assertTrue(pd["stale_principle_index_cleaned"])
        self.assertEqual(pd["chain_4000_removed"], 4000)
        self.assertEqual(pd["fanout_4000_removed"], 4000)

        # End-to-end Stages A -> H lifecycle incl. fresh-subprocess v32 restore & selective revision
        el = run_end_to_end_lifecycle()
        self.assertTrue(el["all_stages_passed"])
        self.assertEqual(el["stage_a_synthesized"], "SUBSET(COMP(REL('R'), REL('R')), REL('R'))")
        self.assertTrue(el["stage_b_recursive_selected"])
        self.assertTrue(el["stage_d_ok"])
        self.assertEqual(el["stage_d_fresh_process_restore"]["arith_6"], "36")
        self.assertTrue(el["stage_e_unseen_transfer_ok"])
        self.assertTrue(el["stage_fg_ok"])
        self.assertEqual(el["stage_fg_revision_report"]["invalidated"], ["conc:logical_only"])
        self.assertEqual(el["stage_fg_revision_report"]["preserved_discovery_only"], ["conc:discovered_only"])
        self.assertEqual(el["stage_fg_revision_report"]["preserved_alt_justification"], ["conc:alt_justified"])
        self.assertEqual(el["stage_fg_revision_report"]["preserved_independent_evidence"], ["conc:indep_verified"])
        self.assertTrue(el["stage_h_continued_learning_ok"])

    def test_autoresearch_cycle61_autonomous_integration_and_grounding(self) -> None:
        from concept.benchmarks.autoresearch_cycle61 import (
            run_autonomous_lifecycle_stages_1_to_8,
            run_deep_dependency_and_grounding_audit,
            run_epistemic_and_legacy_migration_audit,
            run_sparse_execution_audit,
        )

        # 1. Autonomous Stages 1 -> 8 via ordinary resolve(), zero separate rel_store key
        lc = run_autonomous_lifecycle_stages_1_to_8()
        self.assertTrue(lc["all_stages_passed"])
        self.assertFalse(lc["stage4_has_separate_rel_store_key"])
        self.assertTrue(lc["stage5_subprocess_restore_and_transfer"]["rel_store_is_none"])
        self.assertEqual(lc["stage5_subprocess_restore_and_transfer"]["arith_6"], "36")
        self.assertTrue(lc["stage7_continued_learning"]["refuted_not_reused"])
        self.assertTrue(lc["stage8_ablation_fresh_vs_experienced"]["ok"])

        # 2. Well-founded grounding (breaks cycles, propagates invalidated alts, revalidates)
        gr = run_deep_dependency_and_grounding_audit()
        self.assertTrue(gr["all_passed"])

        # 3. Honest insufficient-evidence handling & legacy v32 rel_store migration
        ep = run_epistemic_and_legacy_migration_audit()
        self.assertTrue(ep["empty_evidence_unknown"])
        self.assertTrue(ep["missing_neg_unknown"])
        self.assertTrue(ep["migration_ok"])

        # 4. Sparse execution exactness & hooked transform counts (no flaky wall-clock assertions)
        sp = run_sparse_execution_audit()
        self.assertTrue(sp["numerical_equivalent"])
        self.assertTrue(sp["empty_selection_ok"])
        self.assertTrue(sp["batch_independent_ok"])
        self.assertEqual(sp["scaling"][-1]["hooked_transformed_pairs"], 32)
        self.assertEqual(sp["scaling"][-1]["dense_batch_edge_pairs"], 16384)

    def test_autoresearch_cycle62_authoritative_construction_and_controls(self) -> None:
        from concept.benchmarks.autoresearch_cycle62 import (
            run_authoritative_integrity_suite,
            run_end_to_end_authoritative_lifecycle,
            run_multi_family_autonomous_construction,
        )

        # 1. Single authoritative lifecycle, trusted CALL enforcement, epistemic fixes & auto-recovery
        auth = run_authoritative_integrity_suite()
        self.assertTrue(auth["all_passed"])

        # 2. Multi-family autonomous relational construction (no target_rel_expr!) + depth sweep + ablation
        constr = run_multi_family_autonomous_construction()
        self.assertEqual(constr["astra_omitted_expr_depth_sweep"]["depth_1"]["status"], "unknown")
        self.assertEqual(constr["astra_omitted_expr_depth_sweep"]["depth_2"]["status"], "resolved_by_construction")
        self.assertEqual(constr["ablation_no_ancestor"]["status"], "unknown")
        self.assertTrue(constr["all_3_families_20_of_20"])

        # 3. End-to-end Stages 1 -> 11 lifecycle incl. fresh-subprocess restore & sabotage controls
        lc = run_end_to_end_authoritative_lifecycle()
        self.assertTrue(lc["all_stages_passed"])
        self.assertEqual(lc["stage56_subprocess"]["heldout_20"], 20)
        self.assertTrue(lc["stage11_sabotage"]["normal"]["passed"])
        for mode in ("disabled", "raw", "blind"):
            self.assertFalse(lc["stage11_sabotage"][mode]["passed"])

    def test_autoresearch_cycle65_applicability_and_noise(self) -> None:
        from concept.benchmarks.autoresearch_cycle65 import (
            run_autonomous_applicability_discovery,
            run_elimination_and_evidence_reuse_tournament,
            run_intelligence_noise_scaling_and_tournament,
            run_recursive_applicability_acquisition,
            run_representational_counterexample,
        )

        # 1. Representational counterexample proves TOP is required for rectangularity
        cx = run_representational_counterexample()
        self.assertTrue(cx["top_separates_rectangle"])

        # 2. Autonomous discovery of rectangularity & emptiness as v32 ExprNode tokens
        acq = run_autonomous_applicability_discovery()
        self.assertTrue(acq["passed_level_a_b"])
        self.assertEqual(acq["best_comp_expr"], "SUBSET(COMP(REL('R'), COMP(TOP(), REL('R'))), REL('R'))")
        self.assertEqual(acq["best_conv_expr"], "SUBSET(REL('R'), EMPTY())")

        # 3. Safe elimination (0 incorrect hard exclusions) & sabotage detection (no wall-clock asserts)
        elim = run_elimination_and_evidence_reuse_tournament()
        self.assertTrue(elim["zero_incorrect_hard_exclusions"])
        self.assertTrue(elim["sabotage_caught"])
        self.assertLess(
            elim["cap_512"]["lazy_cached_evidence_reuse"]["ops"],
            elim["cap_512"]["partial_short_circuit"]["ops"],
        )

        # 4. 100x noise scaling recall & scanned count invariant
        noise = run_intelligence_noise_scaling_and_tournament()
        self.assertEqual(noise["scaling_100x_1k_to_100k"]["hybrid_scanned_100k"], 1)
        self.assertEqual(noise["rows"][-1]["hybrid_indexed_applicability"]["recall"], 1.0)

        # 5. Recursive applicability acquisition + ancestor ablation
        rec = run_recursive_applicability_acquisition()
        self.assertTrue(rec["passed_level_f"])

    def test_autoresearch_cycle66_synthesis_proof_and_selection(self) -> None:
        from concept.benchmarks.autoresearch_cycle66 import (
            run_autonomous_retrieval_noise_benchmark,
            run_computational_crossover,
            run_general_proof_experiment,
            run_generic_property_synthesis_experiment,
            run_valid_recursive_applicability,
        )

        # 1. Catalogue-free bottom-up property synthesis (6/6 families 13/13 adversarial)
        syn = run_generic_property_synthesis_experiment()
        self.assertTrue(syn["passed_level_b"])
        self.assertEqual(syn["exact_or_adv_perfect"], 6)

        # 2. General Tarski prover + independent checker (6/6 incl. unfamiliar ideals, 4/4 neg rejected)
        pf = run_general_proof_experiment()
        self.assertTrue(pf["passed_level_c"])
        self.assertTrue(pf["all_theorems_verified"])
        self.assertTrue(pf["all_negatives_rejected"])

        # 3. Autonomous requirement-derived retrieval at 100k (no target_sig / target_id)
        rt = run_autonomous_retrieval_noise_benchmark()
        self.assertEqual(rt["ratio_1k_to_100k"]["scanned_100k"], 1)
        self.assertEqual(rt["ratio_1k_to_100k"]["recall_100k"], 1.0)

        # 4. Valid recursive applicability ablation + nonvacuous coverage
        rec = run_valid_recursive_applicability()
        self.assertTrue(rec["passed_level_f"])
        self.assertGreaterEqual(rec["nonvacuous_verification"]["premise_satisfied"], 100)
        self.assertEqual(rec["nonvacuous_verification"]["violations"], 0)

        # 5. Structural op reduction invariant in crossover benchmark (no flaky wall-clock asserts)
        cr = run_computational_crossover()
        self.assertLess(cr["rows"][-1]["lazy_ops"], cr["rows"][-1]["partial_ops"])

    def test_autoresearch_cycle67_equivalence_and_active_disambiguation(self) -> None:
        from concept.benchmarks.autoresearch_cycle67 import (
            run_cross_domain_active_disambiguation,
            run_equal_answer_economic_controls,
            run_recursive_traversal_and_collisions,
            run_repeated_reuse_regression,
            run_semantic_equivalence_and_proof_transport,
        )

        # 1. Repeated arithmetic/relational reuse, contradiction block & recovery
        rr = run_repeated_reuse_regression()
        self.assertTrue(rr["all_passed"])

        # 2. Canonical equivalence, noncommutativity safety & proof transport recovery
        eq = run_semantic_equivalence_and_proof_transport()
        self.assertTrue(eq["passed_level_b"])
        self.assertEqual(eq["graphs_300"]["wrong"], 0)
        self.assertGreater(eq["graphs_300"]["recovered_by_transport"], 0)

        # 3. Recursive implication traversal & 4,096 common-guard discrimination
        tr = run_recursive_traversal_and_collisions()
        self.assertTrue(tr["passed_level_d_e"])

        # 4. Cross-domain active disambiguation (Boolean 8/8, Arithmetic, Relational)
        ad = run_cross_domain_active_disambiguation()
        self.assertTrue(ad["passed_level_f_g"])
        self.assertEqual(ad["workshop_loo_8"], "8/8")

        # 5. Equal-answer decision-vector parity across all workloads (no wall-clock asserts)
        ec = run_equal_answer_economic_controls()
        self.assertTrue(ec["all_exact_parity"])

    def test_autoresearch_cycle68_hypotheses_and_4096_discrimination(self) -> None:
        from concept.benchmarks.autoresearch_cycle68 import (
            run_autonomous_hypothesis_construction_and_disambiguation,
            run_canon_perf_and_epistemic_noncollapse,
            run_genuine_4096_collision_progressive_discrimination,
        )

        # 1. Catalogue-free competing hypothesis construction + active disambiguation (3 domains)
        auto = run_autonomous_hypothesis_construction_and_disambiguation()
        self.assertTrue(auto["passed_levels_b_c_d"])
        self.assertTrue(auto["boolean"]["verify_partition_ok"])
        self.assertTrue(auto["boolean"]["untouched_held_ok"])
        self.assertTrue(auto["boolean"]["restored_in_v32"])

        # 2. Real 4,096-token identical-conclusion collision progressive discrimination + parity
        col = run_genuine_4096_collision_progressive_discrimination()
        self.assertTrue(col["passed_levels_e_f"])
        self.assertEqual(col["library_tokens"], 4096)
        for q in col["queries"].values():
            self.assertTrue(q["parity_ok"])

        # 3. Memoized canon equivalence parity & non-collapse across scopes
        epi = run_canon_perf_and_epistemic_noncollapse()
        self.assertTrue(epi["passed_level_i"])

    def test_autoresearch_cycle69_prereq_index_and_scaling(self) -> None:
        from concept.benchmarks.autoresearch_cycle69 import (
            run_continual_stream_and_amortization,
            run_correctness_and_authorization_autopsy,
            run_multiscale_and_generalization,
            run_structural_vs_intellectual_guard,
        )

        # 1. All 11 multi-source, auth, revocation, recovery, resolve() & subprocess cases
        corr = run_correctness_and_authorization_autopsy()
        self.assertTrue(corr["all_passed"])

        # 2. Prover-derived intellectual guard across syntactically disjoint properties
        svi = run_structural_vs_intellectual_guard()
        self.assertTrue(svi["intellectual_beyond_syntax"])

        # 3. Exact parity & exact 4*len step scaling across 64 -> 16,384 real tokens (no timing asserts)
        sc = run_multiscale_and_generalization()
        self.assertTrue(sc["all_parity"])
        self.assertEqual([r["unique_cycle_steps"] for r in sc["scaling_rows"]], [12, 16, 20, 24, 28])

        # 4. Continual acquisition stream parity across all 4 waves
        st = run_continual_stream_and_amortization()
        self.assertTrue(st["all_parity"])

    def test_autoresearch_cycle70_coverage_proofs_and_economics(self) -> None:
        from concept.benchmarks.autoresearch_cycle70 import (
            run_adaptive_economics_tournament,
            run_seven_predicate_coverage_and_v32_proofs,
        )

        # 1. Exact 512/512 coverage, live cache invalidation & unified v32 proof re-verification
        cov = run_seven_predicate_coverage_and_v32_proofs()
        self.assertTrue(cov["passed_levels_a_b_c_d"])
        self.assertEqual(cov["exact_512"], 512)
        self.assertEqual(cov["missing_512"], 0)
        self.assertEqual(cov["extra_512"], 0)
        self.assertTrue(cov["rev_cache_ok"])
        self.assertEqual(cov["subprocess_reverified_count"], 5)
        self.assertEqual(cov["subprocess_dropped"], [])
        self.assertEqual(cov["tampered_dropped_count"], 1)
        self.assertTrue(cov["revoked_rect_dropped"])

        # 2. Autonomous economic expression synthesis, transfer & exact parity (no wall-clock asserts)
        econ = run_adaptive_economics_tournament()
        self.assertEqual(econ["acquired_expr"], "SUB(MUL(VAR('p'), VAR('s')), VAR('g'))")
        self.assertTrue(econ["transfer_unfamiliar_scale_ok"])
        self.assertTrue(econ["beats_both_fixed"])
        self.assertTrue(econ["beats_running_avg"])
        for arm_data in econ["arms"].values():
            self.assertTrue(arm_data["parity_ok"])

    def test_autoresearch_cycle71_cache_proofs_and_economics(self) -> None:
        from concept.benchmarks.autoresearch_cycle71 import (
            run_cache_autopsy_and_scaling,
            run_economics_equivalence_and_tournament,
            run_mutation_coverage_and_sabotage,
            run_proof_lifecycle_and_semantic_discrimination,
        )

        # 1. Exact scaling parity & step-count invariant (no flaky wall-clock assertions)
        sc = run_cache_autopsy_and_scaling()
        self.assertTrue(sc["all_parity"])
        self.assertEqual([r["step_evals"] for r in sc["rows"]], [12, 16, 20, 24, 28])

        # 2. All authoritative mutation paths + sabotage catch stale cache
        mut = run_mutation_coverage_and_sabotage()
        self.assertTrue(mut["authoritative_paths_passed"])
        self.assertTrue(mut["sabotage_detected_stale_cache"])
        # Cycle 72 closed the direct dataclass field-write bypass via `_owner_lib` O(1) notification!
        self.assertFalse(mut["mutations"]["direct_field_epistemic_status_bypass"]["stale_cache_observed"])

        # 3. Unified proof lifecycle: auto-verify on restore, semantic group, 9/9 neg controls, goal relevance
        pf = run_proof_lifecycle_and_semantic_discrimination()
        self.assertTrue(pf["passed_level_c_d"])
        self.assertEqual(pf["subprocess_auto_restore"]["exact"], 512)
        self.assertEqual(pf["subprocess_auto_restore"]["excl_total"], 1705)
        self.assertEqual(pf["proof_removal_ablation"]["excluded_total"], 0)
        self.assertTrue(pf["all_9_negative_controls_passed"])
        self.assertTrue(pf["goal_relevance_separation_ok"])
        self.assertTrue(pf["unfamiliar_group_ok"])

        # 4. Matched equivalence control (0 mismatches), real-episode synthesis & context-conditioned gain
        ec = run_economics_equivalence_and_tournament()
        self.assertTrue(ec["equivalence_control"]["exact_equivalence_proven"])
        self.assertEqual(ec["equivalence_control"]["decision_mismatches"], 0)
        self.assertEqual(ec["experience_derived_synthesis"]["real_episodes_expr"], "SUB(MUL(VAR('p'), VAR('s')), VAR('g'))")
        self.assertFalse(ec["experience_derived_synthesis"]["noisy_obs_exact_fit"])
        arms = ec["tournament"]["arms"]
        self.assertEqual(arms["ewma_adaptive"]["ops"], arms["acquired_cost_expr"]["ops"])
        self.assertLess(arms["context_conditioned"]["ops"], arms["ewma_adaptive"]["ops"])
        self.assertEqual(ec["cross_family_transfer"]["acquired_diff_vs_cold_ewma"], 0)

    def test_autoresearch_cycle72_recursive_semantic_organization(self) -> None:
        from concept.benchmarks.autoresearch_cycle72 import (
            run_gate1_foundation,
            run_gate2_autonomous_discovery,
            run_gate3_recursive_organization,
            run_gate4_adaptive_scaling_and_economics,
        )

        # Gate 1: Hardened mutations, copy-isolated certs, strict binding contract & recovery
        g1 = run_gate1_foundation()
        self.assertTrue(g1["passed_gate1"])

        # Gate 2: Autonomous implication discovery via ordinary resolve() + synthesized artifacts
        g2 = run_gate2_autonomous_discovery()
        self.assertTrue(g2["passed_gate2"])
        self.assertEqual(g2["diagnostic_auto_discover"]["selected_goal"], "SUBSET(COMP(REL('R'), REL('R')), REL('R'))")
        self.assertEqual(g2["subprocess_auto_restore"]["exact"], 512)
        self.assertEqual(g2["subprocess_auto_restore"]["excl"], 1705)
        self.assertTrue(g2["discovery_sabotage_ok"])
        self.assertTrue(g2["synthesized_artifacts"]["ok"])

        # Gate 3: Recursive proof composition across Gen 1 -> 5 + epistemic independence
        g3 = run_gate3_recursive_organization()
        self.assertTrue(g3["passed_gate3"])
        self.assertGreaterEqual(g3["gen3_with_retained_reuse"]["composed_reuses"], 2)
        self.assertEqual(g3["gen3_primitive_only"]["composed_reuses"], 0)
        # Cycle 75's goal-directed prover (`has_top`/`has_empty`) boosted primitive-only Gen 3
        # from 26 -> 34 new certs; reuse already holds 8 Gen 2 certs (30 new + 8 prior = 38 total)
        # while using far fewer primitive proofs!
        self.assertGreaterEqual(g3["gen3_with_retained_reuse"]["verified_certs"] + g3["gen2_discovery"]["verified_certs"], g3["gen3_primitive_only"]["verified_certs"])
        self.assertLess(g3["gen3_with_retained_reuse"]["primitive_proofs"], g3["gen3_primitive_only"]["primitive_proofs"])
        self.assertTrue(g3["discovery_aid_independent_of_revocation"])
        self.assertEqual(g3["gen5_512_exact"], 512)
        self.assertTrue(g3["no_useful_prereq_control_clean"])

        # Gate 4: Adaptive guard parity & exact scaling step-count invariant (no timing asserts)
        g4 = run_gate4_adaptive_scaling_and_economics()
        self.assertEqual(g4["adaptive_guard_512_exact"], 512)
        self.assertEqual([r["step_evals"] for r in g4["scaling_with_proof_noise"]], [12, 16, 20, 24, 28])
        self.assertTrue(all(r["hits"] == 1 for r in g4["scaling_with_proof_noise"]))

    def test_autoresearch_cycle73_budgets_bridges_and_auto_discovery(self) -> None:
        from concept.benchmarks.autoresearch_cycle73 import (
            run_gate1_and_2a_budgets_and_bridges,
            run_gate2b_shared_eval_tournament,
            run_gate3_relationship_guided_construction,
            run_gate4_autonomous_discovery_investment,
        )

        # Gate 1 & 2A: Deterministic regression for Astra's 129-call defect + bridge filtering (no timing asserts)
        g12a = run_gate1_and_2a_budgets_and_bridges()
        self.assertTrue(g12a["passed_gate1"])
        self.assertTrue(g12a["passed_bridge_filter"])
        self.assertTrue(g12a["sabotage_reproduced_129_class"])
        for row in g12a["rows"]:
            self.assertLessEqual(row["bounded_no_filter"]["internal_calls"], 1)
            self.assertEqual(row["bounded_with_bridge_filter"]["internal_calls"], 1)
            self.assertEqual(row["bounded_with_bridge_filter"]["failed_probes"], 0)
            self.assertEqual(row["bounded_with_bridge_filter"]["verified"], 1)

        # Gate 2B: Shared evaluation exact parity & memo reuse on 512 competing relationships
        g2b = run_gate2b_shared_eval_tournament()
        self.assertTrue(g2b["all_parity"])
        self.assertGreater(g2b["workloads"]["partial_match"]["shared_memo_hits"], 0)
        self.assertEqual(g2b["workloads"]["group_rejected"]["excluded"], 512)

        # Gate 3: Implication-based conjunction pruning preserves all semantic classes on n=5 audit
        g3 = run_gate3_relationship_guided_construction()
        self.assertTrue(g3["all_audit_exact"])
        self.assertGreater(g3["avg_reduction_pct"], 0.0)

        # Gate 4: Cost-triggered autonomous discovery inside ordinary resolve() + sabotage
        g4 = run_gate4_autonomous_discovery_investment()
        self.assertTrue(g4["passed_gate4"])
        self.assertEqual(g4["auto_exact_512"], 512)
        self.assertFalse(g4["sabotage_triggered"])
        self.assertEqual(g4["sabotage_excluded"], 0)

    def test_autoresearch_cycle74_guided_synthesis_and_direct_first(self) -> None:
        from concept.benchmarks.autoresearch_cycle74 import (
            run_gate1_direct_first_and_bitmasks,
            run_gate2_production_proof_guided_synthesis,
            run_gate3_three_transition_acquisition,
            run_gate4_compression_autopsy_and_online_discovery,
        )

        # Gate 1: direct_first skips helper exams; warm bitmask cache hits (no timing asserts)
        g1 = run_gate1_direct_first_and_bitmasks()
        self.assertTrue(g1["passed_gate1"])

        # Gate 2: ordinary resolve() conjunction synthesis guided by actual retained proof_certs
        g2 = run_gate2_production_proof_guided_synthesis()
        self.assertTrue(g2["passed_gate2"])
        self.assertGreater(g2["guided"]["pruned_by_implication"], 0)
        self.assertEqual(g2["ablate_pruning_off"]["pruned_by_implication"], 0)
        self.assertEqual(g2["ablate_no_certs"]["pruned_by_implication"], 0)
        self.assertTrue(g2["revoked_empty_excluded_from_pruning"])
        self.assertEqual(g2["subprocess_restored"]["pruned"], g2["guided"]["pruned_by_implication"])

        # Gate 3: 3 transitions x 3 seeds outperform expression-only baseline
        g3 = run_gate3_three_transition_acquisition()
        self.assertTrue(g3["passed_gate3"])

        # Gate 4: strictly causal online discovery (no future observations)
        g4 = run_gate4_compression_autopsy_and_online_discovery()
        self.assertTrue(g4["online_no_future_obs"]["ok"])
        self.assertEqual(g4["online_no_future_obs"]["exact_512"], 512)

    def test_autoresearch_cycle75_semantic_relevance_and_fixes(self) -> None:
        from concept.benchmarks.autoresearch_cycle75 import (
            run_gate1_semantic_vs_structural_discrimination,
            run_gate2_mixed_transfer_stream,
            run_gate3_production_fixes,
            run_gate4_warm_bitmask_check,
        )

        # Gate 1: Noncommutative direction & biased-obs soundness separation (distinct targets)
        g1 = run_gate1_semantic_vs_structural_discrimination()
        self.assertTrue(g1["passed_gate1"])

        # Gate 2: Mixed transfer stream eliminates transfer-negative harm & confirms obs control tie
        g2 = run_gate2_mixed_transfer_stream()
        self.assertTrue(g2["fixed_transfer_negative_penalty"])
        self.assertTrue(g2["obs_ctrl_ties_semantic_on_obs_separable"])
        self.assertEqual(g2["semantic_plus_relevance_harmful"], 0)
        self.assertGreater(g2["verified_proof_only_harmful"], 0)

        # Gate 3: 6-role multi-relation subprocess restore, H(ce)/H(ceb)/H(ceba) proofs & k=1 rep
        g3 = run_gate3_production_fixes()
        self.assertTrue(g3["passed_gate3"])

        # Gate 4: Warm bitmask cache skips all signature re-evaluations (no timing asserts)
        g4 = run_gate4_warm_bitmask_check()
        self.assertEqual(g4["warm_sig_evals"], 0)
        self.assertGreater(g4["warm_sig_hits"], 0)
        self.assertEqual(g4["warm_verified"], 1)

    def test_autoresearch_cycle76_closed_feedback_loop(self) -> None:
        from concept.benchmarks.autoresearch_cycle76 import (
            run_gate1_signature_identity_and_epistemics,
            run_gate2_and_3_fresh_process_feedback_loop,
            run_gate4_causal_ablations,
        )

        # Gate 1: Collision-proof SHA-256 signature key & explicit epistemic status separation
        g1 = run_gate1_signature_identity_and_epistemics()
        self.assertTrue(g1["passed_gate1"])

        # Gate 2 & 3: 3-generation fresh-process v32 feedback loop (A -> B -> C)
        g23 = run_gate2_and_3_fresh_process_feedback_loop()
        self.assertTrue(g23["passed_gate2_and_3"])
        self.assertTrue(g23["targets_semantically_distinct"])
        self.assertTrue(g23["all_distinct_ids"])
        # Cycle 77 canonical dedup rightfully reuses `tok:b:dense` on Gen 3 (`dense & r3 -> dense`): 11 unique tokens!
        self.assertEqual(g23["final_tokens"], 11)
        self.assertGreater(g23["final_certs"], 0)
        self.assertGreater(g23["generations"][1]["pruned"], 0)

        # Gate 4: Causal ablations (`no_pruning`, `no_discovery`, `no_promotion`)
        g4 = run_gate4_causal_ablations()
        self.assertTrue(g4["passed_gate4"])

    def test_autoresearch_cycle77_self_regulation(self) -> None:
        from concept.benchmarks.autoresearch_cycle77 import (
            run_gate1_failed_proof_memory,
            run_gate2_library_growth_and_dedup,
            run_gate3_and_4_investment_and_orientation,
        )

        # Gate 1: Persistent failed-proof memory, subprocess persistence & selective reconsideration
        g1 = run_gate1_failed_proof_memory()
        self.assertTrue(g1["passed_gate1"])
        self.assertEqual(sum(g1["cycle77_calls_8_repeats"][2:]), 0)
        self.assertEqual(g1["subprocess_4_repeats"][-1]["calls"], 0)
        self.assertTrue(g1["unrel_kept_skips"])
        self.assertTrue(g1["budget_boost_reconsidered"])
        self.assertTrue(g1["corrupt_record_dropped"])

        # Gate 2: Positive-obs prefilter cuts exams dramatically & canonical dedup reuses tok:b:dense
        g2 = run_gate2_library_growth_and_dedup()
        self.assertTrue(g2["passed_gate2"])
        self.assertTrue(g2["dedup_reused_tok_b_dense"])

        # Gate 3 & 4: Selective investment cuts prover calls & converse orientation discovered
        g34 = run_gate3_and_4_investment_and_orientation()
        self.assertTrue(g34["passed_gate3_and_4"])
        self.assertTrue(g34["converse_orientation_discovered"])


if __name__ == "__main__":
    unittest.main()
