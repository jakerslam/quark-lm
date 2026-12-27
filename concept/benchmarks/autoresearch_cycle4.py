"""Quark Concept — AutoResearch Cycle 4: Autonomous Knowledge Acquisition & Compositional Intelligence."""

import itertools
import json
import random
import statistics
import tempfile
from pathlib import Path

import torch

from concept.architecture.nano import Observation, QuarkNano, verify_proof
from concept.environments.rule_families import DNFClause, FiniteRule, build_rule_families, enumerate_binary_domain
from concept.ontology.registry import build_genesis_registry
from concept.ontology.schema import TruthStatus
from concept.visual.scene_renderer import VisualObject, deterministic_cv_extract, render_scene


def exp1_compilation_verification() -> dict:
    """Verify 3-way semantic equivalence: Neural == Extracted Clauses == Compiled PersistentRule."""
    reg = build_genesis_registry()
    uid_to_idx = {p.uid: i for i, p in enumerate(reg.primitives.all_primitives())}
    vocab = [f"b{i}" for i in range(6)]
    domain = enumerate_binary_domain(6)
    X_all = torch.tensor(domain, dtype=torch.float32)
    q_all = torch.zeros(len(domain), dtype=torch.long)

    out = {}
    for rule in build_rule_families():
        nano = QuarkNano(reg.primitives, uid_to_idx, dim=4)
        for idx, x in enumerate(domain):
            pos = frozenset(vocab[i] for i, v in enumerate(x) if v == 1)
            nano.observe(Observation(f"e{idx}", pos, outcome_name=rule.name, outcome_value=rule.eval_vec(x)))
        res = nano.induce_rule(rule.name, vocab, max_clauses=2, steps=500, lr=0.12, seed=1337)
        rs = res["_slot_model"]

        neural_preds = rs.forward_presence(X_all, q_all).argmax(-1).tolist()
        compiled_preds = []
        gold_preds = []
        for x in domain:
            pos = {vocab[i] for i, v in enumerate(x) if v == 1}
            r_exec = nano.query_deduce(pos, rule.name, max_steps=1)
            compiled_preds.append(int(r_exec.status == TruthStatus.TRUE))
            gold_preds.append(rule.eval_vec(x))

        n_vs_c = sum(a == b for a, b in zip(neural_preds, compiled_preds))
        c_vs_g = sum(a == b for a, b in zip(compiled_preds, gold_preds))
        out[rule.name] = {
            "clauses_compiled": len(res["compiled_rule_ids"]),
            "neural_vs_compiled_equiv": round(n_vs_c / len(domain), 4),
            "compiled_vs_gold_equiv": round(c_vs_g / len(domain), 4),
            "zero_semantic_loss": n_vs_c == len(domain),
        }
    Path("docs/concept_rule_compilation_verification.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("=== 1. Rule Compilation 3-Way Verification (64-state exhaustive domain) ===")
    for k, v in out.items():
        print(f"{k:<24} clauses={v['clauses_compiled']} neural==compiled:{v['neural_vs_compiled_equiv']:.3f} compiled==gold:{v['compiled_vs_gold_equiv']:.3f}")
    return out


def exp2_acquired_recursive_reasoning() -> tuple[dict, dict]:
    """DECISIVE CYCLE 4 TEST:
    QuarkNano learns 4 HIDDEN local rules purely from observations, compiles them,
    saves complete state to disk, reloads a BRAND-NEW QuarkNano instance, and composes
    all 4 rules to solve unfamiliar multi-step queries with verified proofs!
    """
    reg = build_genesis_registry()
    uid_to_idx = {p.uid: i for i, p in enumerate(reg.primitives.all_primitives())}
    nano = QuarkNano(reg.primitives, uid_to_idx, dim=4)

    # Local vocabularies (includes distractors so the engine must discover what's relevant!)
    hidden_specs = (
        ("C", ["A", "B", "X1", "X2"], lambda p: ("A" in p) and ("B" in p)),
        ("E", ["C", "D", "X1", "X3"], lambda p: ("C" in p) and ("D" in p)),
        ("F", ["E", "G", "X2", "X3"], lambda p: ("E" in p) and ("G" not in p)),
        ("I", ["F", "H", "X1", "X2"], lambda p: ("F" in p) and ("H" in p)),
    )

    acq_summary = {}
    for target, vlist, fn in hidden_specs:
        # Expose local exhaustive 4-bit observations (16 obs each) — ZERO multi-step answers!
        for bits in itertools.product((0, 1), repeat=len(vlist)):
            pos = frozenset(vlist[i] for i, b in enumerate(bits) if b == 1)
            nano.observe(Observation(f"{target}_{bits}", pos, outcome_name=target, outcome_value=int(fn(pos))))
        res = nano.induce_rule(target, vlist, max_clauses=1, steps=500, lr=0.12, seed=1337)
        acq_summary[target] = {
            "observations": res["observations_used"],
            "obs_fit_acc": res["observation_fit_acc"],
            "clauses": res["clauses"],
        }

    # Save complete state to disk and reload a BRAND-NEW QuarkNano instance!
    with tempfile.TemporaryDirectory() as tmpdir:
        ckpt_path = Path(tmpdir) / "quark_nano_cycle4.pt"
        disk_bytes = nano.save_state(ckpt_path)
        reloaded = QuarkNano.load_state(ckpt_path, reg.primitives)

    # Now evaluate UNSEEN 4-step compositional queries on the RELOADED engine!
    queries = (
        ("full_chain_positive", {"A", "B", "D", "H"}, "I", TruthStatus.TRUE),
        ("exception_G_blocks_R3", {"A", "B", "D", "H", "G"}, "I", TruthStatus.UNKNOWN),
        ("missing_B_blocks_R1", {"A", "D", "H"}, "I", TruthStatus.UNKNOWN),
        ("missing_H_blocks_R4", {"A", "B", "D"}, "I", TruthStatus.UNKNOWN),
        ("distractors_dont_break", {"A", "B", "D", "H", "X1", "X2", "X3"}, "I", TruthStatus.TRUE),
        ("partial_2step_to_E", {"A", "B", "D"}, "E", TruthStatus.TRUE),
    )
    q_results = {}
    hits = 0
    proofs_valid = 0
    pos_queries = 0
    for qname, init_facts, target, expected in queries:
        r = reloaded.query_deduce(init_facts, target, max_steps=16)
        ok = r.status == expected
        hits += int(ok)
        pv = None
        if expected == TruthStatus.TRUE:
            pos_queries += 1
            pv = verify_proof(init_facts, r.proof, reloaded.rules, target)
            proofs_valid += int(pv)
        q_results[qname] = {
            "expected": expected.value,
            "predicted": r.status.value,
            "correct": ok,
            "steps_used": r.steps_used,
            "proof_verified": pv,
        }

    out = {
        "human_rules_registered": 0,
        "multistep_examples_shown": 0,
        "reloaded_from_disk": True,
        "acquired_local_rules": acq_summary,
        "compositional_queries": q_results,
        "query_accuracy": round(hits / len(queries), 4),
        "positive_proof_verified_rate": round(proofs_valid / max(1, pos_queries), 4),
    }
    resources = {
        **reloaded.resource_report(),
        "actual_serialized_checkpoint_bytes": disk_bytes,
    }
    Path("docs/concept_acquired_recursive_reasoning.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    Path("docs/concept_resource_accounting_v2.json").write_text(json.dumps(resources, indent=2), encoding="utf-8")
    print("\n=== 2. DECISIVE TEST: Hidden Rule World -> Induce -> Save -> Reload -> Compose ===")
    for t, a in acq_summary.items():
        print(f"  Acquired {t}: obs={a['observations']} fit={a['obs_fit_acc']:.3f} clauses={a['clauses']}")
    print(f"  Reloaded multi-step acc: {out['query_accuracy']:.3f} | verified proofs: {out['positive_proof_verified_rate']:.3f}")
    print(f"  Actual disk checkpoint : {disk_bytes:,} bytes | resource_report={reloaded.resource_report()}")
    return out, resources


def _exact_bounded_symbolic_search(obs: list[tuple[tuple[int, ...], int]], n_bits: int = 6) -> FiniteRule | None:
    """Exact 1-2 literal signed conjunctive rule search baseline (returns first consistent rule)."""
    for k in (1, 2):
        for idxs in itertools.combinations(range(n_bits), k):
            for signs in itertools.product((0, 1), repeat=k):
                pos = frozenset(i for i, s in zip(idxs, signs) if s == 1)
                neg = frozenset(i for i, s in zip(idxs, signs) if s == 0)
                c = FiniteRule("sym", "conj", (DNFClause(pos, neg),))
                if all(c.eval_vec(x) == y for x, y in obs):
                    return c
    return None


def exp3_acquisition_tournament() -> dict:
    """Compare DifferentiableRuleSlots vs ExactBoundedSymbolicSearch across 20 random 1-clause rules."""
    domain = enumerate_binary_domain(6)
    rng = random.Random(2027)
    rules: list[FiniteRule] = []
    for ri in range(20):
        k = rng.choice([1, 2])
        idxs = rng.sample(range(6), k)
        pos = frozenset(i for i in idxs if rng.random() < 0.65)
        neg = frozenset(i for i in idxs if i not in pos)
        rules.append(FiniteRule(f"r{ri}", "conj", (DNFClause(pos, neg),)))

    reg = build_genesis_registry()
    uid_to_idx = {p.uid: i for i, p in enumerate(reg.primitives.all_primitives())}
    vocab = [f"b{i}" for i in range(6)]

    out = {}
    for k in (8, 16, 32):
        sym_accs, diff_accs = [], []
        for rule in rules:
            order = list(range(len(domain)))
            rng.shuffle(order)
            tr_obs = [(domain[i], rule.eval_vec(domain[i])) for i in order[:k]]
            unobs = [domain[i] for i in order[k:]]

            sym_r = _exact_bounded_symbolic_search(tr_obs, 6)
            if sym_r is not None:
                sym_accs.append(sum(sym_r.eval_vec(x) == rule.eval_vec(x) for x in unobs) / len(unobs))
            else:
                sym_accs.append(0.5)

            nano = QuarkNano(reg.primitives, uid_to_idx, dim=4)
            for idx, (x, y) in enumerate(tr_obs):
                pos = frozenset(vocab[i] for i, v in enumerate(x) if v == 1)
                nano.observe(Observation(f"o{idx}", pos, outcome_name="t", outcome_value=y))
            nano.induce_rule("t", vocab, max_clauses=1, steps=300, lr=0.12, seed=1337)
            hits = sum(
                int(nano.query_deduce({vocab[i] for i, v in enumerate(x) if v == 1}, "t", max_steps=1).status == TruthStatus.TRUE) == rule.eval_vec(x)
                for x in unobs
            )
            diff_accs.append(hits / len(unobs))
        out[f"k={k}"] = {
            "symbolic_2lit_unobs_acc": round(statistics.mean(sym_accs), 4),
            "diff_rule_slots_unobs_acc": round(statistics.mean(diff_accs), 4),
        }
    Path("docs/concept_active_acquisition_tournament.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("\n=== 3. Rule Acquisition Tournament (20 random rules, unobserved-state acc) ===")
    for k, v in out.items():
        print(f"{k:<5} symbolic_2lit={v['symbolic_2lit_unobs_acc']:.3f} | diff_rule_slots={v['diff_rule_slots_unobs_acc']:.3f}")
    return out


def exp4_visual_transfer_v2() -> dict:
    """Balanced positive/negative visual scenes with LOCAL-ONLY containment edges (genuine 2-hop!)."""
    reg = build_genesis_registry()
    uid_to_idx = {p.uid: i for i, p in enumerate(reg.primitives.all_primitives())}
    nano = QuarkNano(reg.primitives, uid_to_idx, dim=4)

    rng = random.Random(303)
    colors = ("red", "green", "blue", "yellow")
    n_pairs = 30
    pos_ok = neg_ok = local_only_verified = 0

    for i in range(n_pairs):
        c_out, c_mid, c_in = rng.sample(colors, 3)
        # Positive: concentric nested chain (out -> mid -> in)
        sc_pos = render_scene((
            VisualObject("out", "circle", c_out, 32, 32, 22),
            VisualObject("mid", "circle", c_mid, 32, 32, 13),
            VisualObject("in", "circle", c_in, 32, 32, 5),
        ), size=64)
        _, rels_p = deterministic_cv_extract(sc_pos.image)
        # Strip ANY direct (out, contains, in) shortcut edge so 2-hop reasoning is REQUIRED!
        local_p = [(u, r, v) for (u, r, v) in rels_p if not (u == f"cv_{c_out}" and v == f"cv_{c_in}")]
        local_only_verified += int(all(not (u == f"cv_{c_out}" and v == f"cv_{c_in}") for u, _, v in local_p))
        rp = nano.query_transitive_relation(local_p, "contains", f"cv_{c_out}", f"cv_{c_in}")
        pos_ok += int(rp.status == TruthStatus.TRUE and len(rp.proof) == 2)

        # Negative: non-concentric! `in` is OUTSIDE `out` (separate location!)
        sc_neg = render_scene((
            VisualObject("out", "circle", c_out, 20, 20, 14),
            VisualObject("mid", "circle", c_mid, 20, 20, 7),
            VisualObject("in", "circle", c_in, 50, 50, 5),
        ), size=64)
        _, rels_n = deterministic_cv_extract(sc_neg.image)
        rn = nano.query_transitive_relation(rels_n, "contains", f"cv_{c_out}", f"cv_{c_in}")
        neg_ok += int(rn.status == TruthStatus.FALSE)

    res = {
        "n_pairs": n_pairs,
        "direct_edge_stripped_for_2hop": local_only_verified == n_pairs,
        "positive_2hop_acc": round(pos_ok / n_pairs, 4),
        "negative_disjoint_acc": round(neg_ok / n_pairs, 4),
        "balanced_acc": round((pos_ok + neg_ok) / (2 * n_pairs), 4),
    }
    Path("docs/concept_visual_transfer_v2.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print("\n=== 4. Visual Grounding V2 (balanced pos/neg, local-only 2-hop, zero pixel training) ===")
    print(f"pos_2hop={res['positive_2hop_acc']:.3f} neg_disjoint={res['negative_disjoint_acc']:.3f} balanced={res['balanced_acc']:.3f} local_only={res['direct_edge_stripped_for_2hop']}")
    return res


def main() -> None:
    comp = exp1_compilation_verification()
    rec, resources = exp2_acquired_recursive_reasoning()
    tourn = exp3_acquisition_tournament()
    vis = exp4_visual_transfer_v2()
    Path("docs/concept_autoresearch_cycle4.json").write_text(json.dumps({
        "cycle": "autoresearch_cycle_4",
        "compilation_verification": comp,
        "acquired_recursive_reasoning": rec,
        "acquisition_tournament": tourn,
        "visual_transfer_v2": vis,
        "resources": resources,
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
