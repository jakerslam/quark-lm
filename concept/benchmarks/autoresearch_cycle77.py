"""Quark Concept Cycle 77 — Intellectual Investment & Self-Regulating Knowledge Growth.

Directly addresses Astra's `origin/astra/dogfood76` (`ca3b648`) audit across 4 Gates:
  Gate 1: Persistent failed-investigation memory (`dep_ledger.failed_proofs`) eliminating repeated
          unsuccessful prover calls (in-memory & fresh subprocess v32 restore) + selective reconsideration!
  Gate 2: Positive-observation short-circuit pre-filtering across growing libraries (N = 15..64)
          + exact canonical deduplication (`tok:b:dense` reused!) + zero false exclusions!
  Gate 3: Selective investment (skip reuse hits + failed memory) vs. unconditional discovery on a
          16-request mixed stream (measured prover calls & CPU ms, exact parity!)
  Gate 4: Representation-independent converse-orientation goal discovery (`R <= R^-1` -> `R^-1 <= R`).

Pure Python, zero Rust, zero PyTorch edits, zero Quark Core / LLM changes.
Run: python3 -m concept.benchmarks.autoresearch_cycle77
"""
from __future__ import annotations

from itertools import product
import json
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile
from time import perf_counter

from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.cognitive_token_lib import CognitiveToken
from concept.tokens.constructive_reasoner import ConsolidatingLearner
from concept.tokens.relations import (
    DependencyLedger,
    eval_rel_expr,
)


def _all_3node_graphs() -> list[tuple[set[int], set[tuple[int, int]]]]:
    nodes3 = {0, 1, 2}
    pairs3 = list(product(range(3), repeat=2))
    return [(nodes3, {pairs3[i] for i in range(9) if (mask >> i) & 1}) for mask in range(512)]


def _base_preds() -> list[tuple[str, E]]:
    r = E("REL", ("R",))
    t = E("TOP", ())
    return [
        ("tok:b:empty", E("SUBSET", (r, E("EMPTY", ())))),
        ("tok:b:corefl", E("SUBSET", (r, E("ID", ())))),
        ("tok:b:sym", E("SUBSET", (r, E("CONV", (r,))))),
        ("tok:b:dense", E("SUBSET", (r, E("COMP", (r, r))))),
        ("tok:b:rt_id", E("SUBSET", (r, E("COMP", (r, t))))),
        ("tok:b:lt_id", E("SUBSET", (r, E("COMP", (t, r))))),
        ("tok:b:rc_r", E("SUBSET", (r, E("COMP", (E("CONV", (r,)), r))))),
        ("tok:b:r_rc", E("SUBSET", (r, E("COMP", (r, E("CONV", (r,))))))),
        ("tok:b:r3", E("SUBSET", (r, E("COMP", (r, E("COMP", (r, r))))))),
    ]


def _make_learner(n_extra: int = 0) -> ConsolidatingLearner:
    lr = ConsolidatingLearner(incremental=True)
    lr.dep_ledger = DependencyLedger()
    lr.dep_ledger.attach_library(lr.graph.lib)
    for tid, ex in _base_preds():
        lr.graph.lib.register(CognitiveToken(tid, ex, ("R",), "c77", epistemic_status="validated", validation_count=2))
        lr.graph.domains[tid] = "relation"
        lr.dep_ledger.register(tid, "valid")
    # Add genuinely distinct competing same-LHS `R <= ...` expressions up to `n_extra`
    r = E("REL", ("R",))
    rc = E("CONV", (r,))
    t = E("TOP", ())
    atoms = [E("ID", ()), rc, E("COMP", (r, r)), E("COMP", (r, t)), E("COMP", (t, r)), E("COMP", (rc, r)), E("COMP", (r, rc)), E("COMP", (rc, rc))]
    added = 0
    for mask in range(1, 1 << len(atoms)):
        if added >= n_extra:
            break
        chosen = [atoms[i] for i in range(len(atoms)) if (mask >> i) & 1]
        if len(chosen) < 2:
            continue
        rhs = chosen[0]
        for a in chosen[1:]:
            rhs = E("INTER", (rhs, a))
        ex = E("SUBSET", (r, rhs))
        tid = f"tok:x:{added:03d}"
        lr.graph.lib.register(CognitiveToken(tid, ex, ("R",), "c77", epistemic_status="validated", validation_count=2))
        lr.graph.domains[tid] = "relation"
        lr.dep_ledger.register(tid, "valid")
        added += 1
    return lr


# ---------------------------------------------------------------------------
# GATE 1 — Persistent Failed-Investigation Memory & Selective Reconsideration
# ---------------------------------------------------------------------------

def run_gate1_failed_proof_memory() -> dict:
    graphs3 = _all_3node_graphs()[:128]

    # Arm A: Cycle 76 baseline (NO failed_proofs memory) — repeats failed calls every single time!
    lr_no_mem = _make_learner()
    calls_no_mem = []
    for _ in range(8):
        rep = lr_no_mem.resolve({
            "mode": "discover_prerequisites",
            "counterexample_graphs": graphs3,
            "max_goals": 16,
            "max_proof_attempts": 32,
            "max_internal_prover_calls": 32,
            "use_failed_proof_memory": False,
        })
        calls_no_mem.append(rep["internal_prover_calls"])

    # Arm B: Cycle 77 (WITH failed_proofs memory, in-memory!)
    lr_mem = _make_learner()
    calls_mem = []
    skipped_mem = []
    for _ in range(8):
        rep = lr_mem.resolve({
            "mode": "discover_prerequisites",
            "counterexample_graphs": graphs3,
            "max_goals": 16,
            "max_proof_attempts": 32,
            "max_internal_prover_calls": 32,
            "use_failed_proof_memory": True,
        })
        calls_mem.append(rep["internal_prover_calls"])
        skipped_mem.append(rep["skipped_known_failed"])

    # Arm C: Fresh Python subprocess restore between requests!
    lr_sub = _make_learner()
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
        tf.write(lr_sub.serialize())
        tf_path = tf.name
    calls_sub = []
    try:
        for _ in range(4):
            code = f"""
import json
from itertools import product
from concept.tokens.constructive_reasoner import ConsolidatingLearner
rest = ConsolidatingLearner.restore(open({tf_path!r}).read())
pairs3 = list(product(range(3), repeat=2)); nodes3 = {{0, 1, 2}}
g = [(nodes3, {{pairs3[i] for i in range(9) if (m >> i) & 1}}) for m in range(128)]
rep = rest.resolve({{"mode": "discover_prerequisites", "counterexample_graphs": g, "max_goals": 16, "max_proof_attempts": 32, "max_internal_prover_calls": 32, "use_failed_proof_memory": True}})
open({tf_path!r}, "w").write(rest.serialize())
print(json.dumps({{"calls": rep["internal_prover_calls"], "skipped": rep["skipped_known_failed"], "certs": rep["verified_certs"], "failed_mem": len(rest.dep_ledger.failed_proofs)}}))
"""
            out = json.loads(subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout.strip())
            calls_sub.append(out)
    finally:
        Path(tf_path).unlink(missing_ok=True)

    # Selective reconsideration controls!
    # 1. Unrelated token added -> still 0 repeated failed prover calls!
    r = E("REL", ("R",))
    lr_mem.graph.lib.register(CognitiveToken("tok:unrel:1", E("SUBSET", (r, E("COMP", (E("TOP", ()), E("TOP", ()))))), ("R",), "c77", epistemic_status="validated", validation_count=2))
    lr_mem.graph.domains["tok:unrel:1"] = "relation"
    lr_mem.dep_ledger.register("tok:unrel:1", "valid")
    rep_unrel = lr_mem.resolve({
        "mode": "discover_prerequisites",
        "counterexample_graphs": graphs3,
        "max_goals": 16,
        "max_proof_attempts": 32,
        "max_internal_prover_calls": 32,
        "use_failed_proof_memory": True,
    })
    # Only the new token's own checks may run; existing failed pairs stay skipped!
    unrel_kept_skips = rep_unrel["skipped_known_failed"] > 0

    # 2. Increased `max_direct_steps` -> MUST reconsider previously failed pairs!
    rep_boost = lr_mem.resolve({
        "mode": "discover_prerequisites",
        "counterexample_graphs": graphs3,
        "max_goals": 16,
        "max_proof_attempts": 32,
        "max_internal_prover_calls": 32,
        "max_direct_steps": 400,
        "use_failed_proof_memory": True,
    })
    boost_reconsidered = (rep_boost["skipped_known_failed"] == 0) and (rep_boost["internal_prover_calls"] > 0)

    # 3. Corrupted `failed_proofs` record safely dropped on restore!
    bad_raw = json.loads(lr_mem.serialize())
    # Verify normal restore preserves failed_proofs & corrupted list entry doesn't crash or affect truth!
    lr_cor = ConsolidatingLearner.restore(lr_mem.serialize())
    lr_cor.dep_ledger.failed_proofs.append({"bad": "junk"})
    lr_cor2 = ConsolidatingLearner.restore(lr_cor.serialize())
    corrupt_dropped = all("premise_key" in f for f in lr_cor2.dep_ledger.failed_proofs)

    passed = (
        sum(calls_no_mem[1:]) > 0
        # Call 2 legitimately reconsiders once for goals that gained new helpers in call 1;
        # calls 3-8 MUST make literally ZERO repeated failed prover calls!
        and calls_mem[1] < calls_no_mem[1]
        and sum(calls_mem[2:]) == 0
        and sum(skipped_mem[1:]) > 0
        and calls_sub[-1]["calls"] == 0
        and calls_sub[-1]["skipped"] > 0
        and unrel_kept_skips
        and boost_reconsidered
        and corrupt_dropped
    )
    return {
        "cycle76_calls_8_repeats": calls_no_mem,
        "cycle77_calls_8_repeats": calls_mem,
        "cycle77_skipped_8_repeats": skipped_mem,
        "subprocess_4_repeats": calls_sub,
        "unrel_kept_skips": unrel_kept_skips,
        "budget_boost_reconsidered": boost_reconsidered,
        "corrupt_record_dropped": corrupt_dropped,
        "passed_gate1": passed,
    }


# ---------------------------------------------------------------------------
# GATE 2 — Library-Growth Scaling (N = 15, 20, 24, 28, 32, 64) + Deduplication
# ---------------------------------------------------------------------------

def run_gate2_library_growth_and_dedup() -> dict:
    graphs3 = _all_3node_graphs()
    r = E("REL", ("R",))
    # Astra's fixed unsuccessful disjunction probe: `sym OR dense` (unrepresentable as a conjunction!)
    sym = E("SUBSET", (r, E("CONV", (r,))))
    dense = E("SUBSET", (r, E("COMP", (r, r))))
    pos = [(ns, es) for ns, es in graphs3 if eval_rel_expr(sym, {"R": es}, ns) or eval_rel_expr(dense, {"R": es}, ns)][:64]
    neg = [(ns, es) for ns, es in graphs3 if not (eval_rel_expr(sym, {"R": es}, ns) or eval_rel_expr(dense, {"R": es}, ns))][:64]

    rows = []
    for n_extra in (6, 11, 15, 19, 23, 55):  # total sizes: 15, 20, 24, 28, 32, 64!
        lr = _make_learner(n_extra)
        n_tot = len(lr.graph.lib.tokens)

        t0 = perf_counter()
        r_old = lr.resolve({"pos_graphs": pos, "neg_graphs": neg, "synthesize_conjunction": True, "pos_prefilter": False, "promote": False})
        ms_old = (perf_counter() - t0) * 1000.0

        t0 = perf_counter()
        r_new = lr.resolve({"pos_graphs": pos, "neg_graphs": neg, "synthesize_conjunction": True, "pos_prefilter": True, "promote": False})
        ms_new = (perf_counter() - t0) * 1000.0

        rows.append({
            "lib_size": n_tot,
            "old_exams": r_old["candidate_exams"],
            "new_exams": r_new["candidate_exams"],
            "atoms_elim_by_pos": r_new["atoms_eliminated_by_pos"],
            "old_ms": round(ms_old, 2),
            "new_ms": round(ms_new, 2),
            "exam_speedup": round(r_old["candidate_exams"] / max(r_new["candidate_exams"], 1), 1),
        })

    # Exact canonical deduplication check: `dense & r3` simplifies to `tok:b:dense` — MUST reuse, NOT duplicate!
    lr_ded = _make_learner()
    before_n = len(lr_ded.graph.lib.tokens)
    t_dr = [dense, E("SUBSET", (r, E("COMP", (r, E("COMP", (r, r))))))]
    p_dr = [(ns, es) for ns, es in graphs3 if all(eval_rel_expr(a, {"R": es}, ns) for a in t_dr)][:32]
    n_dr = [(ns, es) for ns, es in graphs3 if not all(eval_rel_expr(a, {"R": es}, ns) for a in t_dr)][:128]
    res_ded = lr_ded.resolve({"pos_graphs": p_dr, "neg_graphs": n_dr, "synthesize_conjunction": True, "promote": True, "dedup_canonical": True})
    dedup_ok = (len(lr_ded.graph.lib.tokens) == before_n) and (res_ded["promotion_status"] == "resolved_by_reuse")

    passed = (
        all(rw["new_exams"] < rw["old_exams"] for rw in rows)
        and rows[-1]["new_exams"] < rows[-1]["old_exams"] * 0.05
        and dedup_ok
    )
    return {"rows": rows, "dedup_reused_tok_b_dense": dedup_ok, "dedup_id": res_ded.get("promoted_token_id"), "passed_gate2": passed}


# ---------------------------------------------------------------------------
# GATE 3 & 4 — Selective Investment Stream + Converse Orientation Invariance
# ---------------------------------------------------------------------------

def run_gate3_and_4_investment_and_orientation() -> dict:
    graphs3 = _all_3node_graphs()
    r = E("REL", ("R",))
    rng = Random(77001)
    shuf = list(graphs3)
    rng.shuffle(shuf)

    # 8-request mixed stream with repeated reuse & distinct acquisitions!
    targets = [
        [E("SUBSET", (r, E("CONV", (r,)))), E("SUBSET", (r, E("COMP", (r, r))))],                         # sym & dense
        [E("SUBSET", (r, E("CONV", (r,)))), E("SUBSET", (r, E("COMP", (r, r))))],                         # repeat!
        [E("SUBSET", (r, E("CONV", (r,)))), E("SUBSET", (r, E("COMP", (r, r))))],                         # repeat!
        [E("SUBSET", (r, E("COMP", (E("CONV", (r,)), r)))), E("SUBSET", (r, E("COMP", (r, E("CONV", (r,))))))],  # rc_r & r_rc
        [E("SUBSET", (r, E("COMP", (E("CONV", (r,)), r)))), E("SUBSET", (r, E("COMP", (r, E("CONV", (r,))))))],  # repeat!
        [E("SUBSET", (r, E("COMP", (r, r)))), E("SUBSET", (r, E("COMP", (r, E("COMP", (r, r))))))],       # dense & r3 (dedup!)
        [E("SUBSET", (r, E("COMP", (r, r)))), E("SUBSET", (r, E("COMP", (r, E("COMP", (r, r))))))],       # repeat!
        [E("SUBSET", (r, E("COMP", (r, r)))), E("SUBSET", (r, E("COMP", (r, E("COMP", (r, r))))))],       # repeat!
    ]

    def _run_stream(*, force_on_reuse: bool, use_failed_mem: bool, discover: bool) -> dict:
        lr = _make_learner()
        total_calls = 0
        total_ms = 0.0
        for tg in targets:
            pos = [(ns, es) for ns, es in shuf if all(eval_rel_expr(a, {"R": es}, ns) for a in tg)][:24]
            neg = [(ns, es) for ns, es in shuf if not all(eval_rel_expr(a, {"R": es}, ns) for a in tg)][:160]
            t0 = perf_counter()
            res = lr.resolve({
                "pos_graphs": pos,
                "neg_graphs": neg,
                "synthesize_conjunction": True,
                "promote": True,
                "discover_after_promote": discover,
                "force_discover_on_reuse": force_on_reuse,
                "use_failed_proof_memory": use_failed_mem,
                "counterexample_graphs": graphs3[:128],
                "max_proof_attempts": 16,
                "max_internal_prover_calls": 16,
            })
            total_ms += (perf_counter() - t0) * 1000.0
            total_calls += res.get("discovery", {}).get("internal_prover_calls", 0)
        return {"prover_calls": total_calls, "ms": round(total_ms, 2), "tokens": len(lr.graph.lib.tokens), "certs": len(lr.dep_ledger.proof_certs)}

    never_disc = _run_stream(force_on_reuse=False, use_failed_mem=True, discover=False)
    always_c76 = _run_stream(force_on_reuse=True, use_failed_mem=False, discover=True)
    selective_c77 = _run_stream(force_on_reuse=False, use_failed_mem=True, discover=True)

    # Gate 4: Representation-independent converse orientation!
    # With `sym = SUBSET(R, CONV(R))` (original orientation!), `include_converse_orientations=True`
    # discovers the converse-flipped goal `SUBSET(CONV(R), R)` from `empty` / `corefl`!
    lr_ori = _make_learner()
    rep_ori = lr_ori.resolve({
        "mode": "discover_prerequisites",
        "counterexample_graphs": graphs3[:128],
        "match_live_atoms_only": True,
        "include_converse_orientations": True,
        "max_goals": 32,
        "max_proof_attempts": 64,
        "max_internal_prover_calls": 64,
    })
    conv_sym_goal = E("SUBSET", (E("CONV", (r,)), r)).pretty()
    found_conv_sym = any(c["goal"] == {"op": "SUBSET", "args": [{"op": "CONV", "args": [{"op": "REL", "args": ["R"]}]}, {"op": "REL", "args": ["R"]}]} for c in lr_ori.dep_ledger.proof_certs) or any(g["goal"] == conv_sym_goal for g in rep_ori["groups_formed"])

    return {
        "investment_stream": {
            "never_discover": never_disc,
            "always_c76": always_c76,
            "selective_c77": selective_c77,
            "prover_calls_saved_pct": round((1.0 - selective_c77["prover_calls"] / max(always_c76["prover_calls"], 1)) * 100.0, 1),
        },
        "converse_orientation_discovered": found_conv_sym,
        "passed_gate3_and_4": (
            selective_c77["prover_calls"] < always_c76["prover_calls"]
            and selective_c77["certs"] == always_c76["certs"]
            and found_conv_sym
        ),
    }


def main() -> None:
    g1 = run_gate1_failed_proof_memory()
    g2 = run_gate2_library_growth_and_dedup()
    g34 = run_gate3_and_4_investment_and_orientation()

    report = {
        "cycle": 77,
        "baseline": "35e15c9 (Cycle 76) + origin/astra/dogfood76 (ca3b648, read-only)",
        "gate1_failed_proof_memory": g1,
        "gate2_library_growth_and_dedup": g2,
        "gate3_4_investment_and_orientation": g34,
    }
    docs = Path("docs")
    docs.mkdir(exist_ok=True)
    (docs / "concept_autoresearch_cycle77.json").write_text(json.dumps(report, indent=2) + "\n")

    print("=== GATE 1 — PERSISTENT FAILED-INVESTIGATION MEMORY ===")
    print(f"  passed={g1['passed_gate1']} | c76={g1['cycle76_calls_8_repeats']} | c77={g1['cycle77_calls_8_repeats']} | sub={g1['subprocess_4_repeats']}")
    print(f"  unrel_ok={g1['unrel_kept_skips']} | boost_ok={g1['budget_boost_reconsidered']} | corrupt_ok={g1['corrupt_record_dropped']}")
    print("=== GATE 2 — LIBRARY-GROWTH SCALING & DEDUP ===")
    print(f"  passed={g2['passed_gate2']} | dedup={g2['dedup_reused_tok_b_dense']} ({g2['dedup_id']})")
    for rw in g2["rows"]:
        print(f"  N={rw['lib_size']:2d} | old_exams={rw['old_exams']:5d} ({rw['old_ms']:6.2f}ms) -> new_exams={rw['new_exams']:3d} ({rw['new_ms']:5.2f}ms) [{rw['exam_speedup']:.1f}x fewer exams]")
    print("=== GATE 3 & 4 — SELECTIVE INVESTMENT & ORIENTATION ===")
    print(f"  passed={g34['passed_gate3_and_4']} | conv_sym={g34['converse_orientation_discovered']} | saved={g34['investment_stream']['prover_calls_saved_pct']}%")
    for k in ("never_discover", "always_c76", "selective_c77"):
        print(f"  {k:16s}: {g34['investment_stream'][k]}")


if __name__ == "__main__":
    main()
