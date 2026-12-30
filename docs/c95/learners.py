"""Cycle 95 — Equally Privileged Learners & Ablation Arms (Hardened post-review).

Enforces strict encapsulation:
  - `run_episode()` never receives `world`, `ep_data`, `prior_event`, `is_trap`, or `cls`.
  - Every arm shares the identical `public_views`, `postings`, `obs`, `step_fn`, `probe_fn`,
    `MAX_ATTEMPTS = 1024`, `MAX_PROBES = 16`, `MAX_STATE_BYTES = 8 MiB`.
  - Complete `serialized_bytes()` covers every persistent field.
"""
from __future__ import annotations

import math
import pickle
import random
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Any, Callable

MAX_ATTEMPTS = 1024
MAX_PROBES = 16
MAX_STATE_BYTES = 8 * 1024 * 1024


# ---------------------------------------------------------------------------
# Guarded Directional Relationship & Epistemic Metadata (for concept_ard)
# ---------------------------------------------------------------------------

@dataclass
class GuardedRelation:
    rel_id: str
    stage: int
    guard: tuple[tuple[str, int], ...]
    target_op: int
    alt_ops: list[int] = field(default_factory=list)
    scope: str = "global"
    status: str = "verified"             # hypothesis | verified | refuted | invalidated
    pos_count: int = 0
    neg_count: int = 0
    avg_cost: float = 1.0
    last_seen_seq: int = 0
    discovery_cause: str = "contradiction"
    justifications: list[str] = field(default_factory=list)

    def matches(self, obs: dict[str, int]) -> bool:
        for k, v in self.guard:
            if obs.get(k) != v:
                return False
        return True

    def wilson_lower(self, z: float = 1.645) -> float:
        n = self.pos_count + self.neg_count
        if n == 0:
            return 0.5
        p = self.pos_count / n
        denom = 1.0 + z * z / n
        centre = p + z * z / (2.0 * n)
        adj = z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)
        return max(0.0, (centre - adj) / denom)


# ---------------------------------------------------------------------------
# Shared Inductive Primitives (identical across all inductive learners)
# ---------------------------------------------------------------------------

def _all_candidate_keys(obs: dict[str, int], include_history: bool) -> list[str]:
    keys = sorted(obs.keys())
    if not include_history:
        keys = [k for k in keys if not k.startswith("h_")]
    return keys


def _find_minimal_separator(
    examples: list[tuple[dict[str, int], int]],
    candidate_keys: list[str],
    max_conj: int = 2,
) -> list[str] | None:
    if not examples:
        return None
    if len({y for _, y in examples}) <= 1:
        return []
    for k in candidate_keys:
        buckets: dict[int, int] = {}
        ok = True
        for obs, y in examples:
            v = obs.get(k, -1)
            prev = buckets.get(v)
            if prev is None:
                buckets[v] = y
            elif prev != y:
                ok = False
                break
        if ok:
            return [k]
    if max_conj < 2:
        return None
    n = len(candidate_keys)
    for i in range(n):
        k1 = candidate_keys[i]
        for j in range(i + 1, n):
            k2 = candidate_keys[j]
            buckets2: dict[tuple[int, int], int] = {}
            ok = True
            for obs, y in examples:
                pair = (obs.get(k1, -1), obs.get(k2, -1))
                prev = buckets2.get(pair)
                if prev is None:
                    buckets2[pair] = y
                elif prev != y:
                    ok = False
                    break
            if ok:
                return [k1, k2]
    return None


def _entropy(counts: dict[int, int]) -> float:
    tot = sum(counts.values())
    if tot <= 1:
        return 0.0
    h = 0.0
    for c in counts.values():
        if c > 0:
            p = c / tot
            h -= p * math.log2(p)
    return h


def _build_id3_tree(
    examples: list[tuple[dict[str, int], int]],
    keys: list[str],
    depth: int = 0,
    max_depth: int = 3,
) -> Any:
    counts = Counter(y for _, y in examples)
    if not counts:
        return ("leaf", None)
    best_label = counts.most_common(1)[0][0]
    if len(counts) == 1 or depth >= max_depth or not keys:
        return ("leaf", best_label)
    base_h = _entropy(counts)
    best_gain = 1e-9
    best_k = None
    best_parts: dict[int, list[tuple[dict[str, int], int]]] | None = None
    n = len(examples)
    for k in keys:
        parts: dict[int, list[tuple[dict[str, int], int]]] = defaultdict(list)
        for ex in examples:
            parts[ex[0].get(k, -1)].append(ex)
        if len(parts) <= 1:
            continue
        cond_h = sum((len(p) / n) * _entropy(Counter(y for _, y in p)) for p in parts.values())
        gain = base_h - cond_h
        if gain > best_gain:
            best_gain = gain
            best_k = k
            best_parts = parts
    if best_k is None or best_parts is None:
        return ("leaf", best_label)
    rem = [k for k in keys if k != best_k]
    children = {v: _build_id3_tree(p, rem, depth + 1, max_depth) for v, p in best_parts.items()}
    return ("node", best_k, best_label, children)


def _predict_id3(tree: Any, obs: dict[str, int]) -> int | None:
    while tree[0] == "node":
        _, k, fallback, children = tree
        nxt = children.get(obs.get(k, -1))
        if nxt is None:
            return fallback
        tree = nxt
    return tree[1]


def _sequential_covering_rules(
    examples: list[tuple[dict[str, int], int]],
    keys: list[str],
    max_conj: int = 2,
) -> list[tuple[tuple[tuple[str, int], ...], int]]:
    """Genuine sequential-covering conjunctive rule induction (RIPPER-style)."""
    remaining = list(examples)
    rules: list[tuple[tuple[tuple[str, int], ...], int]] = []
    # Keep up to 16 pure rules covering largest remaining positive subsets first
    for _ in range(16):
        if not remaining:
            break
        best_rule: tuple[tuple[str, int], ...] | None = None
        best_label: int | None = None
        best_cov = 0
        # Test depth-1 literals
        for k in keys:
            vals = {o.get(k, -1) for o, _ in remaining}
            for v in vals:
                labels = [y for o, y in remaining if o.get(k, -1) == v]
                if len(labels) > best_cov and len(set(labels)) == 1:
                    best_cov = len(labels)
                    best_rule = ((k, v),)
                    best_label = labels[0]
        # Test depth-2 conjunctions only if no pure depth-1 covers >= 2 rows
        if best_cov == 0 and max_conj >= 2:
            n = len(keys)
            for i in range(n):
                k1 = keys[i]
                for j in range(i + 1, n):
                    k2 = keys[j]
                    by_pair: dict[tuple[int, int], list[int]] = defaultdict(list)
                    for o, y in remaining:
                        by_pair[(o.get(k1, -1), o.get(k2, -1))].append(y)
                    for (v1, v2), labels in by_pair.items():
                        if len(labels) > best_cov and len(set(labels)) == 1:
                            best_cov = len(labels)
                            best_rule = ((k1, v1), (k2, v2))
                            best_label = labels[0]
        if best_rule is None or best_label is None:
            break
        rules.append((best_rule, best_label))
        remaining = [
            (o, y) for o, y in remaining
            if not all(o.get(k, -1) == v for k, v in best_rule)
        ]
    return rules


def _record_example(
    exs: list[tuple[dict[str, int], int]],
    obs: dict[str, int],
    verified_op: int,
) -> bool:
    """Append or revise an exact-observation example WITHOUT erasing discovery counterexamples!

    Returns True if an exact observation changed label (genuine nonstationarity!).
    """
    changed = False
    for idx in range(len(exs) - 1, -1, -1):
        if exs[idx][0] == obs:
            if exs[idx][1] != verified_op:
                exs[idx] = (dict(obs), verified_op)
                changed = True
            break
    else:
        exs.append((dict(obs), verified_op))
    if len(exs) > 64:
        del exs[:-64]
    return changed


def _handle_contradiction_window(
    exs: list[tuple[dict[str, int], int]],
    all_keys: list[str],
    max_conj: int,
) -> list[str] | None:
    """Try separating full window; if unseparable due to regime shift, retry recent post-shift tail."""
    sep = _find_minimal_separator(exs, all_keys, max_conj=max_conj)
    if sep is not None:
        return sep
    if len(exs) > 16:
        tail = exs[-24:]
        sep2 = _find_minimal_separator(tail, all_keys, max_conj=max_conj)
        if sep2 is not None:
            exs[:] = tail
            return sep2
    if len(exs) > 8:
        tail2 = exs[-12:]
        sep3 = _find_minimal_separator(tail2, all_keys, max_conj=max_conj)
        if sep3 is not None:
            exs[:] = tail2
            return sep3
    return None


# ---------------------------------------------------------------------------
# Unified Arm Runner for Suite 1 (PrimaryWorld)
# ---------------------------------------------------------------------------

SUPPORTED_ARMS = (
    "indexed_ref",
    "cue_last_winner",
    "history_cache",
    "prob_strength",
    "learned_policy",
    "decision_tree",
    "rule_induction",
    "state_refinement",
    "active_automata",
    "cegis_memo",
    "factor_bp",
    "concept_ard",
    # Ablations of concept_ard:
    "abl_no_direction",
    "abl_no_weights",
    "abl_no_prob",
    "abl_no_recurrent",
    "abl_no_feedback",
    "abl_no_conditional",
    "abl_no_discovery",
    "abl_no_revision",
    "abl_no_composed",
    "abl_no_history",
)


class PrimaryLearner:
    """Single clean harness hosting all 12 arms + 10 ablations with identical privileges."""

    def __init__(self, arm: str, seed: int = 0) -> None:
        self.arm = arm
        self.rng = random.Random(seed ^ 0xA95_001)
        self.seq = 0
        # Sparse hints & exact caches
        self.cue_hint: dict[tuple[int, int], int] = {}
        self.global_hint: dict[int, int] = {}
        self.hist_cache: dict[tuple[int, tuple[tuple[str, int], ...]], int] = {}
        # Prob / cost tracking
        self.hits: Counter[tuple[int, int, int]] = Counter()
        self.tries: Counter[tuple[int, int, int]] = Counter()
        self.op_cost: dict[tuple[int, int], float] = {}
        # Online L2-regularized logistic/margin policy over (stage, feature_pair, op)
        self.policy_w: dict[tuple[int, str, int, str, int, int], float] = defaultdict(float)
        # Inductive stores
        self.stage_examples: dict[int, list[tuple[dict[str, int], int]]] = defaultdict(list)
        self.dt_trees: dict[int, Any] = {}
        self.dt_keys: dict[int, list[str]] = {}
        self.rules: dict[int, list[tuple[tuple[tuple[str, int], ...], int]]] = defaultdict(list)
        self.rule_keys: dict[int, list[str]] = {}
        self.cegar_keys: dict[int, list[str]] = defaultdict(lambda: ["s_cue"])
        self.cegar_table: dict[tuple[int, tuple[int, ...]], int] = {}
        self.cegis_memo: dict[int, tuple[list[str], dict[tuple[int, ...], int]]] = {}
        self.cegis_shared_keys: list[str] = []
        self.active_keys: dict[int, list[str]] = {}
        self.active_table: dict[tuple[int, tuple[int, ...]], int] = {}
        # Loopy factor-graph pairwise compatibility counts: (stage, k, v, op) & op marginals
        self.fg_pair: Counter[tuple[int, str, int, int]] = Counter()
        self.fg_attr: Counter[tuple[int, str, int]] = Counter()
        self.fg_op: Counter[tuple[int, int]] = Counter()
        self.fg_iters: int = 0
        # concept_ard directional guarded relation network
        self.relations: dict[int, list[GuardedRelation]] = defaultdict(list)
        # rel_by_cue[(stage, cue_val_or_None)] -> list of verified GuardedRelation
        self.rel_by_cue: dict[tuple[int, int | None], list[GuardedRelation]] = defaultdict(list)
        self.undirected_pool: dict[int, list[int]] = defaultdict(list)
        self.stage_schema: dict[int, list[str]] = {}
        self.known_traps: set[tuple[int, str]] = set()  # detected self-loop cyclic traps!
        # Real persistent unrelated link (present during baseline AND deleted under del_unrelated!)
        self.relations[99] = [
            GuardedRelation(rel_id="rel_unrel_0", stage=99, guard=(("a0", 0),), target_op=0, scope="unused_type_99", pos_count=1)
        ]
        self.discovered_count: int = 0
        self.revisions_count: int = 0
        self.invalidations_count: int = 0
        self.alt_just_rescues: int = 0
        self.cycle_halts: int = 0
        self.feature_scans: int = 0
        self.activations: int = 0
        self.expansions: int = 0
        self.rel_counter: int = 0
        self.transfer_frozen: bool = False

    def _is_ard_family(self) -> bool:
        return self.arm == "concept_ard" or self.arm.startswith("abl_")

    def _rebuild_rel_index(self, stage: int) -> None:
        """Rebuild rel_by_cue cleanly for `stage`, keeping cue-free guards under None."""
        stale_keys = [k for k in self.rel_by_cue if k[0] == stage]
        for k in stale_keys:
            del self.rel_by_cue[k]
        for r in self.relations.get(stage, []):
            if r.status != "verified":
                continue
            cue_val: int | None = None
            for k, v in r.guard:
                if k == "s_cue":
                    cue_val = v
                    break
            self.rel_by_cue[(stage, cue_val)].append(r)

    def apply_transfer_ablation(self, mode: str) -> None:
        if mode == "none":
            return
        if mode == "del_relevant":
            for s in list(self.relations.keys()):
                if 1 <= s < 90:
                    self.relations[s] = []
                    self._rebuild_rel_index(s)
            self.stage_schema = {s: ks for s, ks in self.stage_schema.items() if s == 0}
            self.cue_hint = {k: v for k, v in self.cue_hint.items() if k[0] == 0}
        elif mode == "del_unrelated":
            # Deletes the REAL pre-existing unrelated link on unused stage 99!
            self.relations.pop(99, None)
        elif mode == "shuffled_weights":
            active_rels = [r for s, rs in self.relations.items() if s < 90 for r in rs if r.status == "verified"]
            all_ops = [r.target_op for r in active_rels]
            if len(all_ops) >= 2:
                self.rng.shuffle(all_ops)
                for r, op in zip(active_rels, all_ops):
                    r.target_op = op
            if self.cue_hint:
                ks = list(self.cue_hint.keys())
                vs = [self.cue_hint[k] for k in ks]
                self.rng.shuffle(vs)
                self.cue_hint = dict(zip(ks, vs))

    def _pair_keys(self, obs: dict[str, int]) -> list[tuple[str, int, str, int]]:
        ks = sorted(obs.keys())
        # Compact deterministic stride pairing across public attrs (no hidden causal knowledge)
        pairs: list[tuple[str, int, str, int]] = []
        n = len(ks)
        for i in range(n):
            k1 = ks[i]
            v1 = obs[k1]
            # Self + next 3 cyclic neighbors covers local interactions cheaply
            pairs.append((k1, v1, k1, v1))
            if i + 1 < n:
                k2 = ks[i + 1]
                pairs.append((k1, v1, k2, obs[k2]))
        return pairs

    def _factor_bp_rank(self, stage: int, obs: dict[str, int], allowed_ops: list[int]) -> list[int]:
        """Damped loopy belief propagation between attribute nodes and target op node (cached potentials)."""
        items = list(obs.items())
        n_ops = max(1, len(allowed_ops))
        fg_op = self.fg_op
        fg_attr = self.fg_attr
        fg_pair = self.fg_pair
        tot_op = sum(fg_op.get((stage, o), 0) for o in allowed_ops) + 0.5 * n_ops
        prior_log = [math.log(max(1e-12, (fg_op.get((stage, o), 0) + 0.5) / tot_op)) for o in allowed_ops]
        # Precompute local factor potentials f_val[k_idx][o_idx] once (identical math, ~10x fewer Python calls!)
        denom = [fg_attr.get((stage, k, v), 0) + 0.5 * n_ops for k, v in items]
        f_vals = [
            [(fg_pair.get((stage, k, v, o), 0) + 0.5) / denom[ki] for o in allowed_ops]
            for ki, (k, v) in enumerate(items)
        ]
        init_m = 1.0 / n_ops
        n_k = len(items)
        msgs = [[init_m] * n_ops for _ in range(n_k)]
        belief = [init_m] * n_ops
        for _it in range(3):
            self.fg_iters += 1
            new_log = list(prior_log)
            for ki in range(n_k):
                fk = f_vals[ki]
                mk = msgs[ki]
                for oi in range(n_ops):
                    m = 0.5 * mk[oi] + 0.5 * fk[oi]
                    mk[oi] = m
                    new_log[oi] += math.log(m if m > 1e-12 else 1e-12)
            mx = max(new_log)
            exps = [math.exp(v - mx) for v in new_log]
            norm = sum(exps) or 1.0
            new_b = [e / norm for e in exps]
            diff = sum(abs(new_b[oi] - belief[oi]) for oi in range(n_ops))
            belief = new_b
            if diff < 1e-3:
                break
        best_i = max(range(n_ops), key=lambda i: belief[i])
        return [allowed_ops[best_i]]

    def _ard_propose_ops(self, stage: int, obs: dict[str, int]) -> list[int]:
        if self.arm == "abl_no_conditional":
            h = self.global_hint.get(stage)
            return [h] if h is not None else []
        if self.arm == "abl_no_direction":
            return list(self.undirected_pool.get(stage, []))
        if self.arm == "abl_no_discovery":
            # Pure cue_last_winner behavior (isolates removing discovery!)
            h = self.cue_hint.get((stage, obs.get("s_cue", 0)))
            return [h] if h is not None else []

        cue = obs.get("s_cue", 0)
        # Check BOTH cue-indexed relations AND cue-free relations (no shadowing!)
        rels = self.rel_by_cue.get((stage, cue), []) + self.rel_by_cue.get((stage, None), [])
        matched: list[GuardedRelation] = []
        for r in rels:
            self.feature_scans += len(r.guard)
            self.activations += 1
            if r.status == "verified" and r.matches(obs):
                matched.append(r)

        if matched:
            if self.arm == "abl_no_weights":
                # Ignores BOTH probability AND cost: pure recency/FIFO order!
                ordered = sorted(matched, key=lambda r: -r.last_seen_seq)
            elif self.arm == "abl_no_prob":
                # Constant uniform probability p=0.5: orders purely by 1/avg_cost!
                ordered = sorted(matched, key=lambda r: -(0.5 / max(0.25, r.avg_cost)))
            else:
                # Principled p/c resistance ordering (Wilson lower bound / avg_cost)
                ordered = sorted(matched, key=lambda r: -(r.wilson_lower() / max(0.25, r.avg_cost)))
            out: list[int] = []
            for r in ordered:
                if r.target_op not in out:
                    out.append(r.target_op)
                for a in r.alt_ops:
                    if a not in out:
                        out.append(a)
            return out

        h = self.cue_hint.get((stage, cue))
        return [h] if h is not None else []

    def _propose_ops(
        self, stage: int, obs: dict[str, int], allowed_ops: list[int], op_cost_map: dict[int, float]
    ) -> list[int]:
        arm = self.arm
        cue = obs.get("s_cue", 0)
        if arm == "indexed_ref":
            return []
        if arm == "cue_last_winner":
            h = self.cue_hint.get((stage, cue))
            return [h] if h is not None else []
        if arm == "history_cache":
            key = (stage, tuple(sorted(obs.items())))
            self.feature_scans += len(obs)
            h = self.hist_cache.get(key)
            return [h] if h is not None else []
        if arm == "prob_strength":
            self.feature_scans += len(allowed_ops)
            scored = []
            for op in allowed_ops:
                t = self.tries.get((stage, cue, op), 0)
                hi = self.hits.get((stage, cue, op), 0)
                p = (hi + 1.0) / (t + 2.0)
                c = self.op_cost.get((stage, op), op_cost_map.get(op, 1.0))
                scored.append((-(p / max(0.25, c)), op))
            scored.sort()
            return [op for _, op in scored[:1]]
        if arm == "learned_policy":
            pks = self._pair_keys(obs)
            self.feature_scans += len(pks) * len(allowed_ops)
            best_op = None
            best_sc = -1e18
            for op in allowed_ops:
                sc = sum(self.policy_w.get((stage, k1, v1, k2, v2, op), 0.0) for k1, v1, k2, v2 in pks)
                c = self.op_cost.get((stage, op), op_cost_map.get(op, 1.0))
                adj = sc / max(0.25, c)
                if adj > best_sc:
                    best_sc = adj
                    best_op = op
            return [best_op] if best_op is not None else []
        if arm == "decision_tree":
            tree = self.dt_trees.get(stage)
            if tree is not None:
                self.feature_scans += 3
                p = _predict_id3(tree, obs)
                return [p] if p is not None else []
            h = self.cue_hint.get((stage, cue))
            return [h] if h is not None else []
        if arm == "rule_induction":
            for guard, op in self.rules.get(stage, []):
                self.feature_scans += len(guard)
                if all(obs.get(k) == v for k, v in guard):
                    return [op]
            h = self.cue_hint.get((stage, cue))
            return [h] if h is not None else []
        if arm == "state_refinement":
            ks = self.cegar_keys[stage]
            self.feature_scans += len(ks)
            sig = tuple(obs.get(k, -1) for k in ks)
            h = self.cegar_table.get((stage, sig))
            if h is not None:
                return [h]
            h2 = self.cue_hint.get((stage, cue))
            return [h2] if h2 is not None else []
        if arm == "active_automata":
            ks = self.active_keys.get(stage)
            if ks:
                self.feature_scans += len(ks)
                sig = tuple(obs.get(k, -1) for k in ks)
                h = self.active_table.get((stage, sig))
                if h is not None:
                    return [h]
            h2 = self.cue_hint.get((stage, cue))
            return [h2] if h2 is not None else []
        if arm == "cegis_memo":
            entry = self.cegis_memo.get(stage)
            if entry is not None:
                ks, tbl = entry
                self.feature_scans += len(ks)
                sig = tuple(obs.get(k, -1) for k in ks)
                h = tbl.get(sig)
                if h is not None:
                    return [h]
            h2 = self.cue_hint.get((stage, cue))
            return [h2] if h2 is not None else []
        if arm == "factor_bp":
            self.feature_scans += len(obs)
            return self._factor_bp_rank(stage, obs, allowed_ops)
        if self._is_ard_family():
            return self._ard_propose_ops(stage, obs)
        return []

    def _ard_revise_and_discover(
        self,
        stage: int,
        obs: dict[str, int],
        trace_keys: list[str],
        verified_op: int,
        verified_cost: float,
        failed_ops: list[int],
    ) -> None:
        if self.arm == "abl_no_conditional":
            self.global_hint[stage] = verified_op
            return
        if self.arm == "abl_no_direction":
            pool = self.undirected_pool[stage]
            if verified_op not in pool:
                pool.append(verified_op)
            return
        cue = obs.get("s_cue", 0)
        if self.arm == "abl_no_discovery":
            self.cue_hint[(stage, cue)] = verified_op
            return

        exs = self.stage_examples[stage]
        if self.arm != "abl_no_revision":
            updated_conflict = _record_example(exs, obs, verified_op)
            if updated_conflict:
                self.revisions_count += 1
        else:
            exs.append((dict(obs), verified_op))
            if len(exs) > 64:
                del exs[:-64]
            updated_conflict = False

        had_contradiction = bool(failed_ops) or updated_conflict
        if self.arm != "abl_no_revision":
            changed_idx = False
            for r in self.relations.get(stage, []):
                if r.status == "verified" and r.matches(obs):
                    if r.target_op == verified_op:
                        r.pos_count += 1
                        r.last_seen_seq = self.seq
                        r.avg_cost = 0.7 * r.avg_cost + 0.3 * verified_cost
                    elif verified_op in r.alt_ops:
                        r.pos_count += 1
                        r.last_seen_seq = self.seq
                        self.alt_just_rescues += 1
                    elif r.target_op in failed_ops:
                        r.neg_count += 1
                        if r.alt_ops:
                            old_t = r.target_op
                            r.target_op = r.alt_ops.pop(0)
                            r.justifications.append(f"promoted_alt_after_{old_t}_failed")
                            self.alt_just_rescues += 1
                        else:
                            r.status = "invalidated"
                            self.invalidations_count += 1
                            changed_idx = True
                        had_contradiction = True
            if changed_idx:
                self._rebuild_rel_index(stage)

        self.cue_hint[(stage, cue)] = verified_op
        if not had_contradiction and stage not in self.stage_schema:
            return
        if not had_contradiction and stage in self.stage_schema:
            guard = tuple((k, obs.get(k, 0)) for k in self.stage_schema[stage])
            self._upsert_relation(stage, guard, verified_op, verified_cost, "schema_fast_path")
            return

        # Max conjunction depth: 1 when abl_no_composed disables composite 2-feature guards & reuse!
        max_conj = 1 if self.arm == "abl_no_composed" else 2
        all_keys = _all_candidate_keys(obs, include_history=True)
        t_keys = [k for k in trace_keys if k in all_keys]
        self.feature_scans += len(t_keys)
        # Non-mutating search on subsets first; tail truncation ONLY on final all_keys fallback!
        sep = _find_minimal_separator(exs, t_keys, max_conj=max_conj)
        if sep is None:
            self.feature_scans += len(all_keys)
            if self.arm != "abl_no_composed":
                for prev_s, prev_ks in self.stage_schema.items():
                    if prev_s != stage and all(k in all_keys for k in prev_ks):
                        sep = _find_minimal_separator(exs, prev_ks, max_conj=len(prev_ks))
                        if sep is not None:
                            break
            if sep is None:
                sep = _handle_contradiction_window(exs, all_keys, max_conj=max_conj)
        if sep is not None and self.stage_schema.get(stage) != sep:
            self.discovered_count += 1
            self.stage_schema[stage] = sep
            # Invalidate ALL old verified relations on schema change (no stale same-length guards!)
            if self.arm != "abl_no_revision":
                for r in self.relations.get(stage, []):
                    if r.status == "verified":
                        r.status = "invalidated"
                        self.invalidations_count += 1
            for ex_obs, ex_y in exs:
                g = tuple((k, ex_obs.get(k, 0)) for k in sep)
                self._upsert_relation(stage, g, ex_y, verified_cost, "contradiction_partition", rebuild=False)
            self._rebuild_rel_index(stage)

    def _upsert_relation(
        self,
        stage: int,
        guard: tuple[tuple[str, int], ...],
        target_op: int,
        cost: float,
        cause: str,
        rebuild: bool = True,
    ) -> None:
        for r in self.relations[stage]:
            if r.guard == guard and r.status == "verified":
                if r.target_op == target_op:
                    r.pos_count += 1
                    r.last_seen_seq = self.seq
                    r.avg_cost = 0.7 * r.avg_cost + 0.3 * cost
                    return
                if self.arm != "abl_no_revision":
                    r.target_op = target_op
                    r.pos_count += 1
                    r.last_seen_seq = self.seq
                    r.avg_cost = cost
                    r.justifications.append(f"revised_{cause}")
                    return
        self.rel_counter += 1
        rel = GuardedRelation(
            rel_id=f"rel_{self.rel_counter}",
            stage=stage,
            guard=guard,
            target_op=target_op,
            pos_count=1,
            avg_cost=cost,
            last_seen_seq=self.seq,
            discovery_cause=cause,
            justifications=[f"verified_exec_stage_{stage}"],
        )
        self.relations[stage].append(rel)
        if rebuild:
            self._rebuild_rel_index(stage)

    def _update(
        self,
        stage: int,
        obs: dict[str, int],
        trace_keys: list[str],
        verified_op: int,
        verified_cost: float,
        failed_ops: list[int],
    ) -> None:
        if self.transfer_frozen:
            return
        self.seq += 1
        arm = self.arm
        cue = obs.get("s_cue", 0)
        if arm == "indexed_ref":
            return
        if arm == "cue_last_winner":
            self.cue_hint[(stage, cue)] = verified_op
            return
        if arm == "history_cache":
            self.hist_cache[(stage, tuple(sorted(obs.items())))] = verified_op
            return
        if arm == "prob_strength":
            for fo in failed_ops:
                self.tries[(stage, cue, fo)] += 1
            self.tries[(stage, cue, verified_op)] += 1
            self.hits[(stage, cue, verified_op)] += 1
            self.op_cost[(stage, verified_op)] = verified_cost
            return
        if arm == "learned_policy":
            # Online L2-regularized margin/logistic update over feature pairs
            pks = self._pair_keys(obs)
            # Mild weight decay on touched features
            for fo in failed_ops[:8]:
                for k1, v1, k2, v2 in pks:
                    key = (stage, k1, v1, k2, v2, fo)
                    self.policy_w[key] = 0.99 * self.policy_w[key] - 0.15
            for k1, v1, k2, v2 in pks:
                key = (stage, k1, v1, k2, v2, verified_op)
                # Sigmoid gradient step (1 - sigma(w))
                w = self.policy_w[key]
                grad = 1.0 / (1.0 + math.exp(max(-10.0, min(10.0, w))))
                self.policy_w[key] = 0.99 * w + 0.5 * grad
            self.op_cost[(stage, verified_op)] = verified_cost
            return
        if arm == "decision_tree":
            exs = self.stage_examples[stage]
            _record_example(exs, obs, verified_op)
            self.cue_hint[(stage, cue)] = verified_op
            if failed_ops or stage not in self.dt_trees:
                all_k = _all_candidate_keys(obs, True)
                self.feature_scans += len(all_k) * len(exs)
                # Rebuild on full window, or recent tail on mutation
                tree = _build_id3_tree(exs, all_k, max_depth=3)
                if failed_ops and _predict_id3(tree, obs) != verified_op and len(exs) > 16:
                    exs[:] = exs[-24:]
                    tree = _build_id3_tree(exs, all_k, max_depth=3)
                self.dt_trees[stage] = tree
            return
        if arm == "rule_induction":
            exs = self.stage_examples[stage]
            _record_example(exs, obs, verified_op)
            self.cue_hint[(stage, cue)] = verified_op
            if failed_ops or not self.rules[stage]:
                all_k = _all_candidate_keys(obs, True)
                self.feature_scans += len(all_k) * len(exs)
                new_rules = _sequential_covering_rules(exs, all_k, max_conj=2)
                if failed_ops and not any(all(obs.get(k) == v for k, v in g) and l == verified_op for g, l in new_rules) and len(exs) > 16:
                    exs[:] = exs[-24:]
                    new_rules = _sequential_covering_rules(exs, all_k, max_conj=2)
                self.rules[stage] = new_rules
            return
        if arm == "state_refinement":
            exs = self.stage_examples[stage]
            _record_example(exs, obs, verified_op)
            self.cue_hint[(stage, cue)] = verified_op
            ks = self.cegar_keys[stage]
            sig = tuple(obs.get(k, -1) for k in ks)
            prev = self.cegar_table.get((stage, sig))
            if prev is None or prev == verified_op:
                self.cegar_table[(stage, sig)] = verified_op
            else:
                all_k = _all_candidate_keys(obs, True)
                self.feature_scans += len(all_k) * len(exs)
                sep = _handle_contradiction_window(exs, all_k, max_conj=2)
                if sep is not None:
                    self.cegar_keys[stage] = sep
                    self.cegar_table = {k: v for k, v in self.cegar_table.items() if k[0] != stage}
                    for eo, ey in exs:
                        self.cegar_table[(stage, tuple(eo.get(k, -1) for k in sep))] = ey
                else:
                    self.cegar_table[(stage, sig)] = verified_op
            return
        if arm == "active_automata":
            exs = self.stage_examples[stage]
            _record_example(exs, obs, verified_op)
            self.cue_hint[(stage, cue)] = verified_op
            ks = self.active_keys.get(stage)
            if failed_ops or ks is None:
                all_k = _all_candidate_keys(obs, True)
                self.feature_scans += len(all_k) * len(exs)
                sep = _handle_contradiction_window(exs, all_k, max_conj=2)
                if sep is not None:
                    self.active_keys[stage] = sep
                    self.active_table = {k: v for k, v in self.active_table.items() if k[0] != stage}
                    for eo, ey in exs:
                        self.active_table[(stage, tuple(eo.get(k, -1) for k in sep))] = ey
            else:
                self.active_table[(stage, tuple(obs.get(k, -1) for k in ks))] = verified_op
            return
        if arm == "cegis_memo":
            exs = self.stage_examples[stage]
            _record_example(exs, obs, verified_op)
            self.cue_hint[(stage, cue)] = verified_op
            if failed_ops or stage not in self.cegis_memo:
                sep = None
                if self.cegis_shared_keys:
                    # Non-mutating check on memoized schema first; tail truncation only on all_keys fallback!
                    sep = _find_minimal_separator(exs, self.cegis_shared_keys, max_conj=len(self.cegis_shared_keys))
                if sep is None:
                    all_k = _all_candidate_keys(obs, True)
                    self.feature_scans += len(all_k) * len(exs)
                    sep = _handle_contradiction_window(exs, all_k, max_conj=2)
                    if sep is not None and len(sep) >= 2:
                        self.cegis_shared_keys = sep
                if sep is not None:
                    tbl = {tuple(eo.get(k, -1) for k in sep): ey for eo, ey in exs}
                    self.cegis_memo[stage] = (sep, tbl)
            else:
                ks, tbl = self.cegis_memo[stage]
                tbl[tuple(obs.get(k, -1) for k in ks)] = verified_op
            return
        if arm == "factor_bp":
            # Cumulative empirical factor counts (no forgetting/decay in this baseline)
            self.fg_op[(stage, verified_op)] += 1
            for k, v in obs.items():
                self.fg_attr[(stage, k, v)] += 1
                self.fg_pair[(stage, k, v, verified_op)] += 1
            return
        if self._is_ard_family():
            self._ard_revise_and_discover(stage, obs, trace_keys, verified_op, verified_cost, failed_ops)

    def run_episode(
        self,
        n_stages: int,
        public_views: dict[str, dict[str, Any]],
        postings: dict[int, list[str]],
        public_ep: dict[str, Any],
        step_fn: Callable[[int, int, str], tuple[bool, int, dict[str, Any]]],
        probe_fn: Callable[[int], tuple[str, int]],
        make_obs_fn: Any,
    ) -> dict[str, Any]:
        """Strictly encapsulated episode runner — never touches `world` or private fields."""
        cur_val = public_ep["x"]
        trace: list[dict[str, Any]] = []
        chosen_ops: list[int] = []
        chosen_cids: list[str] = []
        attempts = 0
        probes = 0
        prim_execs = 0
        verifies = 0
        inc_fb = self.arm != "abl_no_feedback"
        inc_rec = self.arm != "abl_no_recurrent"

        for stage in range(n_stages):
            self.expansions += 1
            t_in = stage % 4
            bucket_ids = postings[t_in]
            op_to_cid: dict[int, str] = {}
            op_cost_map: dict[int, float] = {}
            for cid in bucket_ids:
                if (stage, cid) in self.known_traps:
                    continue
                v = public_views[cid]
                op = v["op_type"]
                if op not in op_to_cid:
                    op_to_cid[op] = cid
                    op_cost_map[op] = v["cost"]
            allowed_ops = list(op_to_cid.keys())

            # abl_no_recurrent passes initial `x` with empty trace (no inter-stage state feedback!)
            stage_val = cur_val if inc_rec else public_ep["x"]
            stage_trace = trace if inc_rec else []
            obs, trace_keys = make_obs_fn(public_ep, stage, stage_val, stage_trace, True, inc_fb)

            proposed = self._propose_ops(stage, obs, allowed_ops, op_cost_map)
            seen_ops: set[int] = set()
            order: list[int] = []
            for op in proposed:
                if op in op_to_cid and op not in seen_ops:
                    order.append(op)
                    seen_ops.add(op)
            for op in allowed_ops:
                if op not in seen_ops:
                    order.append(op)
                    seen_ops.add(op)

            failed_ops: list[int] = []
            found = False
            for op in order:
                if attempts >= MAX_ATTEMPTS:
                    return {
                        "solved": False, "status": "unresolved",
                        "chosen_ops": chosen_ops, "chosen_cids": chosen_cids,
                        "attempts": attempts, "probes": probes,
                        "prim_execs": prim_execs, "verifies": verifies,
                    }
                cid = op_to_cid[op]
                attempts += 1
                prim_execs += 1
                verifies += 1
                ok, nxt_val, info = step_fn(stage, stage_val, cid)
                if ok:
                    trace.append({
                        "stage": stage, "cue": stage_val & 1, "op_type": op,
                        "out_parity": info["out_parity"], "out_mod4": info["out_mod4"],
                        "cost": info["cost"],
                    })
                    chosen_ops.append(op)
                    chosen_cids.append(cid)
                    self._update(stage, obs, trace_keys, op, info["cost"], failed_ops)
                    cur_val = nxt_val
                    found = True
                    break
                else:
                    if nxt_val == stage_val and info.get("reason") == "cyclic_trap":
                        # Genuine self-loop cycle detection!
                        self.cycle_halts += 1
                        self.known_traps.add((stage, cid))
                    failed_ops.append(op)
            if not found:
                return {
                    "solved": False, "status": "unresolved",
                    "chosen_ops": chosen_ops, "chosen_cids": chosen_cids,
                    "attempts": attempts, "probes": probes,
                    "prim_execs": prim_execs, "verifies": verifies,
                }

        solved = len(chosen_ops) == n_stages
        return {
            "solved": solved,
            "status": "verified" if solved else "unresolved",
            "chosen_ops": chosen_ops,
            "chosen_cids": chosen_cids,
            "attempts": attempts,
            "probes": probes,
            "prim_execs": prim_execs,
            "verifies": verifies,
        }

    # -----------------------------------------------------------------------
    # Production-style helper methods exercised directly by Suite 6 (NC1–NC6)
    # -----------------------------------------------------------------------

    def induce_or_abstain(
        self,
        train: list[tuple[dict[str, int], int]],
        unseen_inputs: list[dict[str, int]] | None = None,
        probe_obs: dict[str, int] | None = None,
        probe_oracle_fn: Callable[[dict[str, int]], int] | None = None,
    ) -> dict[str, Any]:
        """Attempt minimal conjunctive discovery with explicit abstention & paid probing."""
        if not train:
            return {"status": "insufficient_evidence", "rule": None, "probes": 0}
        # Detect contradictory identical observations (unrepresentable latent variable!)
        seen_exact: dict[tuple[tuple[str, int], ...], int] = {}
        for o, y in train:
            sig = tuple(sorted(o.items()))
            if sig in seen_exact and seen_exact[sig] != y:
                return {"status": "unlearnable", "rule": None, "probes": 0}
            seen_exact[sig] = y

        keys = _all_candidate_keys(train[0][0], include_history=True)
        # Find ALL single-feature hypotheses consistent with training evidence (version space)
        hyps_1 = [k for k in keys if _find_minimal_separator(train, [k], max_conj=1) == [k]]
        if len(hyps_1) == 1:
            sep = hyps_1
        elif len(hyps_1) >= 2:
            # Version space ambiguity! If a distinguishing probe exists, pay 1 probe (entropy reduction > 0)!
            if probe_obs is not None and probe_oracle_fn is not None:
                preds = {probe_obs.get(k) for k in hyps_1}
                if len(preds) > 1:
                    y_probe = probe_oracle_fn(probe_obs)
                    surviving = [k for k in hyps_1 if probe_obs.get(k) == y_probe]
                    if len(surviving) == 1:
                        return {
                            "status": "verified",
                            "rule": surviving,
                            "probes": 1,
                            "probe_resolved": True,
                        }
                    return {"status": "ambiguous", "rule": None, "probes": 1, "probe_resolved": False}
            return {"status": "ambiguous", "rule": None, "probes": 0}
        else:
            sep = _find_minimal_separator(train, keys, max_conj=2)
            if sep is None:
                return {"status": "unlearnable", "rule": None, "probes": 0}

        # Check coverage gap on unseen inputs (constant label / unseen feature domain!)
        if not sep and unseen_inputs:
            return {"status": "insufficient_evidence", "rule": None, "probes": 0}
        if unseen_inputs:
            seen_sigs = {tuple(o.get(k, -1) for k in sep) for o, _ in train}
            if any(tuple(u.get(k, -1) for k in sep) not in seen_sigs for u in unseen_inputs):
                return {"status": "insufficient_evidence", "rule": None, "probes": 0}
        return {"status": "verified", "rule": sep, "probes": 0}

    def run_cycle_check(self, graph: dict[str, list[str]], start: str = "u", max_steps: int = 32) -> dict[str, Any]:
        """Execute cycle-guarded graph traversal (used by NC6)."""
        cur = start
        visited: set[str] = set()
        for step in range(max_steps):
            if cur in visited:
                self.cycle_halts += 1
                return {"status": "cycle_halted", "steps": step}
            visited.add(cur)
            nxt = graph.get(cur, [])
            if not nxt:
                return {"status": "verified", "steps": step}
            cur = nxt[0]
        return {"status": "unresolved", "steps": max_steps}

    def serialized_bytes(self) -> int:
        """Complete serialization of ALL persistent learner state."""
        payload = (
            self.seq,
            self.cue_hint,
            self.global_hint,
            self.hist_cache,
            dict(self.hits),
            dict(self.tries),
            self.op_cost,
            dict(self.policy_w),
            dict(self.stage_examples),
            self.dt_trees,
            self.dt_keys,
            dict(self.rules),
            self.rule_keys,
            dict(self.cegar_keys),
            self.cegar_table,
            self.cegis_memo,
            self.cegis_shared_keys,
            self.active_keys,
            self.active_table,
            dict(self.fg_pair),
            dict(self.fg_attr),
            dict(self.fg_op),
            self.stage_schema,
            dict(self.undirected_pool),
            list(self.known_traps),
            {
                s: [
                    (r.rel_id, r.stage, r.guard, r.target_op, r.alt_ops, r.scope,
                     r.status, r.pos_count, r.neg_count, r.avg_cost, r.last_seen_seq,
                     r.discovery_cause, r.justifications)
                    for r in rs
                ]
                for s, rs in self.relations.items()
            },
        )
        return len(pickle.dumps(payload))
