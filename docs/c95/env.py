"""Cycle 95 — Unified Typed Computational World & Task Suites (Hardened post-review).

Pure Python, zero external dependencies, zero production imports.
Enforces strict encapsulation: learners receive only `public_view()` dicts,
opaque attribute maps, and step/probe closures — never raw `world` objects,
`is_trap`, `prior_event`, `causal_attr_key`, `causal_probe_id`, or `cls` codes.
"""
from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass, field
from typing import Any, Callable

# ---------------------------------------------------------------------------
# Fixed primitive basis (never expanded per task)
# ---------------------------------------------------------------------------

def _p_id(x: int) -> int: return x & 1
def _p_not(x: int) -> int: return (x ^ 1) & 1
def _p_and(a: int, b: int) -> int: return a & b & 1
def _p_or(a: int, b: int) -> int: return (a | b) & 1
def _p_xor(a: int, b: int) -> int: return (a ^ b) & 1
def _p_eq(a: int, b: int) -> int: return int((a & 1) == (b & 1))
def _p_nand(a: int, b: int) -> int: return (a & b & 1) ^ 1
def _p_rot_l(x: int) -> int: return ((x << 1) | (x >> 3)) & 0xF
def _p_swap(x: int) -> int: return ((x & 0x3) << 2) | ((x >> 2) & 0x3)
def _p_mask(x: int, m: int) -> int: return x ^ (m & 0xF)
def _p_parity(x: int) -> int: return bin(x & 0xF).count("1") & 1
def _p_mod4_step(x: int, r: int, stage: int) -> int: return (2 * x + r + stage) & 0xFF

PRIMITIVES: dict[str, Callable[..., int]] = {
    "PRIM_ID": _p_id,
    "PRIM_NOT": _p_not,
    "PRIM_AND": _p_and,
    "PRIM_OR": _p_or,
    "PRIM_XOR": _p_xor,
    "PRIM_EQ": _p_eq,
    "PRIM_NAND": _p_nand,
    "PRIM_ROT_L": _p_rot_l,
    "PRIM_SWAP": _p_swap,
    "PRIM_MASK": _p_mask,
    "PRIM_PARITY": _p_parity,
    "PRIM_MOD4_STEP": _p_mod4_step,
}


def _det_seed(base_seed: int, tag: str) -> int:
    """Process-independent deterministic seed derivation (never uses salted hash())."""
    h = hashlib.sha256(f"{base_seed}:{tag}".encode()).digest()
    return int.from_bytes(h[:8], "big") % (2**31 - 1)


def build_confirmatory_seeds(n: int = 32) -> list[int]:
    seeds: list[int] = []
    for i in range(n):
        h = hashlib.sha256(f"quark-c95-confirmatory-v1:{i}".encode()).digest()
        seeds.append(int.from_bytes(h[:8], "big") % (2**31 - 1))
    return seeds


DEV_SEEDS = [1001, 1002, 1003, 1004]


# ---------------------------------------------------------------------------
# Concept & typed library records
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Concept:
    concept_id: str          # opaque hash ID (never encodes role or correctness)
    type_in: int             # public input port type
    type_out: int            # public output port type
    op_type: int             # public structural role/op_type tag (transferable)
    port: int                # public port index (permuted on transfer)
    cost: float              # intrinsic execution cost
    mask_param: int = 0      # private parameter (omitted from public_view)
    is_compositional: bool = False
    is_trap: bool = False    # private cyclic dead-end marker (omitted from public_view)
    ast: tuple[Any, ...] = ()

    def public_view(self) -> dict[str, Any]:
        """Strictly public view — omits `is_trap` and `mask_param`."""
        return {
            "concept_id": self.concept_id,
            "type_in": self.type_in,
            "type_out": self.type_out,
            "op_type": self.op_type,
            "port": self.port,
            "cost": self.cost,
            "is_compositional": self.is_compositional,
            "ast": self.ast,
        }


def _opaque_id(rng: random.Random, prefix: str = "c") -> str:
    return f"{prefix}_{rng.getrandbits(48):012x}"


# ---------------------------------------------------------------------------
# Suite 1: Primary Missing-Dependency & Recurrent Multi-Stage World
# ---------------------------------------------------------------------------

@dataclass
class PrimaryWorld:
    seed: int
    n_stages: int
    k_alts: int
    n_unrelated: int
    concepts: dict[str, Concept]
    type_postings: dict[int, list[str]]
    _stage_cue_to_route_ops: dict[tuple[int, int, int], tuple[int, int]]
    _stage_costs: dict[int, tuple[float, float]]
    _transfer_concepts: dict[str, Concept]
    _transfer_postings: dict[int, list[str]]
    _port_perm_transfer: list[int]
    # Adaptation mutation parameters (applied at ep >= 192; non-overlapping stages!)
    _sub_stage: int
    _sub_old_op: int
    _sub_new_op: int
    _withdraw_stage: int
    _withdraw_route: int          # 0 or 1: disables one of two admissible routes on _withdraw_stage
    _cost_flip_stage: int         # distinct from _withdraw_stage so both routes remain active!
    _causal_attr_key: str
    _causal_probe_id: int
    _episodes_raw: list[dict[str, Any]] = field(default_factory=list)

    def public_views(self, phase: str) -> tuple[dict[str, dict[str, Any]], dict[int, list[str]]]:
        """Return strictly public concept dicts (NO private fields) and postings."""
        src = self._transfer_concepts if phase == "transfer" else self.concepts
        post = self._transfer_postings if phase == "transfer" else self.type_postings
        return {cid: c.public_view() for cid, c in src.items()}, post

    def public_postings_and_views(self, phase: str) -> tuple[dict[str, dict[str, Any]], dict[int, list[str]]]:
        return self.public_views(phase)

    def episode_public(self, ep_idx: int, hide_causal_attr: bool = False) -> dict[str, Any]:
        ep = self._episodes_raw[ep_idx]
        attrs = dict(ep["attrs"])
        if hide_causal_attr:
            # Used ONLY by abl_no_history harness mask — learners never learn causal_attr_key!
            attrs.pop(self._causal_attr_key, None)
        return {"ep": ep["ep"], "x": ep["x"], "attrs": attrs}

    def phase_of(self, ep_idx: int) -> str:
        if ep_idx < 128:
            return "acquisition"
        if ep_idx < 192:
            return "transfer"
        return "adaptation"

    def active_route_ops(self, stage: int, cue: int, hist_par: int, ep_idx: int) -> tuple[tuple[int, float], ...]:
        op0, op1 = self._stage_cue_to_route_ops[(stage, cue, hist_par)]
        c0, c1 = self._stage_costs[stage]
        if ep_idx >= 192:
            if stage == self._cost_flip_stage:
                c0, c1 = c1, c0
            if stage == self._sub_stage:
                if op0 == self._sub_old_op:
                    op0 = self._sub_new_op
                if op1 == self._sub_old_op:
                    op1 = self._sub_new_op
            if stage == self._withdraw_stage:
                # Only withdraw on _withdraw_stage so _cost_flip_stage still has 2 routes
                # and _sub_stage substitution is NEVER shadowed by withdrawal!
                return ((op1, c1),) if self._withdraw_route == 0 else ((op0, c0),)
        return ((op0, c0), (op1, c1))

    def make_step_closure(self, ep_idx: int) -> Callable[[int, int, str], tuple[bool, int, dict[str, Any]]]:
        """Encapsulated execution closure hiding `prior_event` and private `world` state."""
        ep = self._episodes_raw[ep_idx]
        hist_par = ep["prior_event"]
        phase = self.phase_of(ep_idx)
        concepts = self._transfer_concepts if phase == "transfer" else self.concepts

        def _step(stage: int, cur_val: int, concept_id: str) -> tuple[bool, int, dict[str, Any]]:
            c = concepts.get(concept_id)
            if c is None:
                return False, cur_val, {"reason": "unknown_concept", "cost": 0.0}
            if c.is_trap:
                # Cyclic dead-end trap: returns unchanged value (self-loop!)
                return False, cur_val, {"reason": "cyclic_trap", "cost": c.cost, "trap": True}
            if c.type_in != (stage % 4):
                return False, cur_val, {"reason": "type_mismatch", "cost": c.cost}
            cue = cur_val & 1
            admissible = self.active_route_ops(stage, cue, hist_par, ep_idx)
            cost_map = dict(admissible)
            if c.op_type in cost_map:
                nxt = _p_mod4_step(cur_val, c.op_type, stage)
                return True, nxt, {
                    "reason": "verified",
                    "cost": cost_map[c.op_type],
                    "out_parity": nxt & 1,
                    "out_mod4": nxt & 3,
                    "op_type": c.op_type,
                    "alt_available": len(admissible) > 1,
                }
            return False, cur_val, {"reason": "wrong_op", "cost": c.cost, "op_type": c.op_type}

        return _step

    def make_probe_closure(self, ep_idx: int) -> Callable[[int], tuple[str, int]]:
        """Encapsulated paid probe closure (1.0 ms per call in primary metric)."""
        ep = self._episodes_raw[ep_idx]
        hist_par = ep["prior_event"]

        def _probe(probe_id: int) -> tuple[str, int]:
            if probe_id == self._causal_probe_id:
                return (f"pr_{probe_id}", hist_par)
            return (f"pr_{probe_id}", (ep["x"] >> ((probe_id % 4) + 1)) & 1)

        return _probe


def make_primary_world(seed: int, k_alts: int = 8, n_unrelated: int = 100) -> PrimaryWorld:
    rng = random.Random(_det_seed(seed, f"primary:{k_alts}:{n_unrelated}"))
    n_stages = rng.randint(3, 6)  # guaranteed >= 3 so sub, withdraw, cost_flip are DISTINCT stages!
    n_types = 4
    n_distractors = 8

    concepts: dict[str, Concept] = {}
    type_postings: dict[int, list[str]] = {t: [] for t in range(n_types + 8)}

    for t in range(n_types):
        ids_here: list[str] = []
        for op in range(k_alts):
            cid = _opaque_id(rng, "c")
            cost = 1.0 + (0.25 if op % 2 == 1 else 0.0)
            c = Concept(
                concept_id=cid,
                type_in=t,
                type_out=(t + 1) % n_types,
                op_type=op,
                port=op % 8,
                cost=cost,
                is_compositional=(op % 3 == 0),
                is_trap=(op == k_alts - 1 and k_alts >= 4),
                ast=("PRIM_MOD4_STEP", t, op),
            )
            concepts[cid] = c
            ids_here.append(cid)
        rng.shuffle(ids_here)
        type_postings[t] = ids_here

    for i in range(n_unrelated):
        ut = 4 + (i % 8)
        cid = _opaque_id(rng, "u")
        c = Concept(
            concept_id=cid,
            type_in=ut,
            type_out=(ut + 1) % 12,
            op_type=i % max(2, k_alts),
            port=i % 8,
            cost=2.0,
            ast=("PRIM_XOR", ut),
        )
        concepts[cid] = c
        type_postings[ut].append(cid)

    # Disjoint transfer library: brand new opaque IDs + permuted ports
    port_perm = list(range(8))
    rng.shuffle(port_perm)
    t_concepts: dict[str, Concept] = {}
    t_postings: dict[int, list[str]] = {t: [] for t in range(n_types + 8)}
    for cid, c in concepts.items():
        ncid = _opaque_id(rng, "t")
        nc = Concept(
            concept_id=ncid,
            type_in=c.type_in,
            type_out=c.type_out,
            op_type=c.op_type,
            port=port_perm[c.port],
            cost=c.cost,
            is_compositional=c.is_compositional,
            is_trap=c.is_trap,
            ast=c.ast,
        )
        t_concepts[ncid] = nc
        t_postings[c.type_in].append(ncid)
    for t in range(n_types):
        rng.shuffle(t_postings[t])

    # Ground-truth law: stage 0 is cue-sufficient; stages >= 1 require BOTH s_cue AND prior_event!
    usable_ops = max(2, k_alts - (1 if k_alts >= 4 else 0))
    stage_cue_to_route_ops: dict[tuple[int, int, int], tuple[int, int]] = {}
    stage_costs: dict[int, tuple[float, float]] = {}
    for s in range(n_stages):
        stage_costs[s] = (1.0, 1.5)
        for cue in (0, 1):
            base0 = rng.randrange(usable_ops)
            base1 = (base0 + 1 + rng.randrange(max(1, usable_ops - 1))) % usable_ops
            if s == 0:
                stage_cue_to_route_ops[(s, cue, 0)] = (base0, base1)
                stage_cue_to_route_ops[(s, cue, 1)] = (base0, base1)
            else:
                alt0 = (base0 + 2) % usable_ops
                if alt0 in (base0, base1):
                    alt0 = (base1 + 1) % usable_ops
                alt1 = (alt0 + 1) % usable_ops
                if alt1 in (base0, base1, alt0) and usable_ops >= 4:
                    alt1 = (alt0 + 2) % usable_ops
                stage_cue_to_route_ops[(s, cue, 0)] = (base0, base1)
                stage_cue_to_route_ops[(s, cue, 1)] = (alt0, alt1)

    # Distinct adaptation stages (since n_stages >= 3):
    # - sub_stage = 1 (substitution affects BOTH routes if op matches, never shadowed!)
    # - withdraw_stage = 2 (route 0 or 1 withdrawn; alternative justification survives!)
    # - cost_flip_stage = 0 (both routes still active, costs flip 1.0 <-> 1.5!)
    sub_stage = 1
    withdraw_stage = 2
    cost_flip_stage = 0
    withdraw_route = rng.randrange(2)
    old_ops = {stage_cue_to_route_ops[(sub_stage, c, h)][r] for c in (0, 1) for h in (0, 1) for r in (0, 1)}
    sub_old_op = stage_cue_to_route_ops[(sub_stage, 0, 0)][0]
    sub_new_op = next((o for o in range(usable_ops) if o not in old_ops), (sub_old_op + 1) % usable_ops)

    c_key = f"a{seed % n_distractors}"
    causal_probe_id = rng.randrange(4)

    episodes: list[dict[str, Any]] = []
    for ep in range(256):
        x = rng.randrange(1, 1024)
        prior_event = (ep & 1) ^ ((ep >> 1) & 1)
        attrs = {f"a{d}": rng.randrange(2) for d in range(n_distractors)}
        attrs[c_key] = prior_event
        episodes.append({
            "ep": ep,
            "x": x,
            "attrs": attrs,
            "prior_event": prior_event,
        })

    return PrimaryWorld(
        seed=seed,
        n_stages=n_stages,
        k_alts=k_alts,
        n_unrelated=n_unrelated,
        concepts=concepts,
        type_postings=type_postings,
        _stage_cue_to_route_ops=stage_cue_to_route_ops,
        _stage_costs=stage_costs,
        _transfer_concepts=t_concepts,
        _transfer_postings=t_postings,
        _port_perm_transfer=port_perm,
        _sub_stage=sub_stage,
        _sub_old_op=sub_old_op,
        _sub_new_op=sub_new_op,
        _withdraw_stage=withdraw_stage,
        _withdraw_route=withdraw_route,
        _cost_flip_stage=cost_flip_stage,
        _causal_attr_key=c_key,
        _causal_probe_id=causal_probe_id,
        _episodes_raw=episodes,
    )


def make_obs_dict(
    public_ep: dict[str, Any],
    stage: int,
    cur_val: int,
    trace: list[dict[str, Any]],
    include_history: bool = True,
    include_feedback: bool = True,
) -> tuple[dict[str, int], list[str]]:
    obs: dict[str, int] = dict(public_ep["attrs"])
    obs["s_cue"] = (cur_val if include_feedback else public_ep["x"]) & 1
    obs["s_mod4"] = (cur_val if include_feedback else public_ep["x"]) & 3
    trace_keys = ["s_cue"]
    if include_history:
        if trace:
            last = trace[-1]
            obs["h_op"] = last["op_type"] % 4
            obs["h_par"] = last["out_parity"]
            obs["h_mod"] = last["out_mod4"]
            obs["h_prev_cue"] = last["cue"]
            trace_keys.extend(["h_par", "h_op", "h_mod", "h_prev_cue"])
        else:
            obs["h_op"] = 0
            obs["h_par"] = 0
            obs["h_mod"] = 0
            obs["h_prev_cue"] = 0
    return obs, trace_keys


# ---------------------------------------------------------------------------
# Suite 2: Nine Heterogeneous Missing-Relationship Families (F1–F9)
# ---------------------------------------------------------------------------

def generate_hetero_task(seed: int, family: str) -> dict[str, Any]:
    """Deterministic task generator using SHA-256 (no salted Python hash()!)."""
    rng = random.Random(_det_seed(seed, f"hetero:{family}"))
    n_dist = 6
    ops = [0, 1, 2, 3]

    def _base_obs() -> dict[str, int]:
        return {f"a{i}": rng.randrange(2) for i in range(n_dist)}

    train: list[tuple[dict[str, int], int]] = []
    test: list[tuple[dict[str, int], int]] = []

    if family == "F1_history_dep":
        c_key = f"a{rng.randrange(n_dist)}"
        for split, count in ((train, 32), (test, 24)):
            for i in range(count):
                o = _base_obs()
                o["s_cue"] = i & 1
                o[c_key] = (i >> 1) & 1
                split.append((o, (o[c_key] << 1) | o["s_cue"]))
        return {"family": family, "ops": ops, "train": train, "test": test, "causal_keys": {c_key, "s_cue"}}

    if family == "F2_conjunction":
        k0, k1 = rng.sample([f"a{i}" for i in range(n_dist)], 2)
        for split, count in ((train, 40), (test, 24)):
            for i in range(count):
                o = _base_obs()
                o[k0] = i & 1
                o[k1] = (i >> 1) & 1
                split.append((o, 1 if (o[k0] ^ o[k1]) else 0))
        return {"family": family, "ops": [0, 1], "train": train, "test": test, "causal_keys": {k0, k1}}

    if family == "F3_equiv":
        def eval_ast(node: tuple[Any, ...], env: dict[str, int]) -> int:
            op = node[0]
            if op == "VAR": return env[node[1]] & 1
            if op == "NOT": return eval_ast(node[1], env) ^ 1
            if op == "AND": return eval_ast(node[1], env) & eval_ast(node[2], env)
            if op == "OR": return eval_ast(node[1], env) | eval_ast(node[2], env)
            if op == "XOR": return eval_ast(node[1], env) ^ eval_ast(node[2], env)
            raise ValueError(op)
        pairs = [
            (("NOT", ("OR", ("NOT", ("VAR", "x")), ("NOT", ("VAR", "y")))), ("AND", ("VAR", "x"), ("VAR", "y")), True),
            (("NOT", ("AND", ("NOT", ("VAR", "x")), ("NOT", ("VAR", "y")))), ("OR", ("VAR", "x"), ("VAR", "y")), True),
            (("NOT", ("NOT", ("XOR", ("VAR", "x"), ("VAR", "y")))), ("XOR", ("VAR", "y"), ("VAR", "x")), True),
            (("OR", ("VAR", "x"), ("VAR", "y")), ("AND", ("VAR", "x"), ("VAR", "y")), False),
            (("XOR", ("VAR", "x"), ("VAR", "y")), ("OR", ("VAR", "x"), ("VAR", "y")), False),
            (("AND", ("VAR", "x"), ("OR", ("VAR", "y"), ("VAR", "z"))), ("OR", ("AND", ("VAR", "x"), ("VAR", "y")), ("AND", ("VAR", "x"), ("VAR", "z"))), True),
            (("AND", ("VAR", "x"), ("VAR", "y")), ("AND", ("VAR", "x"), ("VAR", "z")), False),
        ]
        domain = [{"x": (m >> 2) & 1, "y": (m >> 1) & 1, "z": m & 1} for m in range(8)]
        return {"family": family, "pairs": pairs, "domain": domain, "eval_ast": eval_ast}

    if family == "F4_intermediate_result":
        # 4 stages; cue = parity(v & 0xF) mixes all computed bits; includes misleading strong prior & cyclic trap (op=4)!
        law = [[rng.randrange(4) for _ in range(2)] for _ in range(4)]
        misleading_prior = [(law[s][0] + 1) % 4 for s in range(4)]
        xs_train = [rng.randrange(1, 256) for _ in range(32)]
        xs_test = [rng.randrange(1, 256) for _ in range(24)]
        return {
            "family": family,
            "law": law,
            "misleading_prior": misleading_prior,
            "trap_op": 4,
            "train_xs": xs_train,
            "test_xs": xs_test,
            "n_stages": 4,
            "ops": [0, 1, 2, 3, 4],
        }

    if family == "F5_composed_procedure":
        masks = rng.sample(range(1, 16), 4)  # WITHOUT replacement!
        pairs = [(i, j, masks[i], masks[j], i == j) for i in range(4) for j in range(4)]
        return {"family": family, "masks": masks, "pairs": pairs, "domain": list(range(16))}

    if family == "F6_context_applicability":
        ctx_k, feat_k = rng.sample([f"a{i}" for i in range(n_dist)], 2)
        for split, count in ((train, 36), (test, 24)):
            for i in range(count):
                o = _base_obs()
                o[ctx_k] = i & 1
                o[feat_k] = (i >> 1) & 1
                y = o[feat_k] if o[ctx_k] == 1 else (o[feat_k] + 2)
                split.append((o, y))
        return {"family": family, "ops": ops, "train": train, "test": test, "causal_keys": {ctx_k, feat_k}}

    if family == "F7_dormant_relevant":
        a_old, a_dormant = rng.sample([f"a{i}" for i in range(n_dist)], 2)
        # Single continuous stream: phase 1 (0..31) followed seamlessly by shifted phase 2 (32..63)!
        stream: list[tuple[dict[str, int], int]] = []
        for i in range(32):
            o = _base_obs()
            o[a_old] = i & 1
            o[a_dormant] = (i >> 1) & 1
            stream.append((o, o[a_old]))
        for i in range(32):
            o = _base_obs()
            o[a_old] = i & 1
            o[a_dormant] = (i >> 1) & 1
            stream.append((o, 2 + o[a_dormant]))
        test2: list[tuple[dict[str, int], int]] = []
        for i in range(24):
            o = _base_obs()
            o[a_old] = i & 1
            o[a_dormant] = (i >> 1) & 1
            test2.append((o, 2 + o[a_dormant]))
        return {"family": family, "ops": ops, "stream": stream, "test": test2, "old_key": a_old, "new_key": a_dormant}

    if family == "F8_structural_transfer":
        # Disjoint opaque concept IDs for train vs test; only public `op_type` role matches!
        perm = list(range(4))
        rng.shuffle(perm)
        k0, k1 = rng.sample([f"a{i}" for i in range(n_dist)], 2)
        id_map_acq = {op: _opaque_id(rng, "s") for op in ops}
        id_map_tr = {op: _opaque_id(rng, "z") for op in ops}
        cid_to_role_acq = {cid: op for op, cid in id_map_acq.items()}
        cid_to_role_tr = {cid: op for op, cid in id_map_tr.items()}
        for i in range(40):
            o = _base_obs()
            o[k0] = i & 1
            o[k1] = (i >> 1) & 1
            op = perm[(o[k0] << 1) | o[k1]]
            train.append((o, id_map_acq[op]))  # type: ignore[arg-type]
        for i in range(24):
            o = _base_obs()
            o[k0] = i & 1
            o[k1] = (i >> 1) & 1
            op = perm[(o[k0] << 1) | o[k1]]
            test.append((o, id_map_tr[op]))  # type: ignore[arg-type]
        return {
            "family": family,
            "ops": ops,
            "train": train,
            "test": test,
            "cid_to_role_acq": cid_to_role_acq,
            "cid_to_role_tr": cid_to_role_tr,
            "id_map_tr": id_map_tr,
            "causal_keys": {k0, k1},
        }

    if family == "F9_env_change":
        # Continuous stream: pre-change dual routes ({0,2} / {1,3}) with costs {0:1.0, 2:1.5};
        # post-change: withdrawal of route 0 on k0==0 (2 survives!), substitution of 1->4 on k0==1, cost reversal!
        k0 = f"a{rng.randrange(n_dist)}"
        pre, post = [], []
        for i in range(24):
            o = _base_obs()
            o[k0] = i & 1
            valid = {0: 1.0, 2: 1.5} if o[k0] == 0 else {1: 1.0, 3: 1.5}
            pre.append((o, valid))
        for i in range(24):
            o = _base_obs()
            o[k0] = i & 1
            # k0==0: op 0 withdrawn, alt op 2 survives! k0==1: op 1 substituted by op 4, op 3 becomes cheaper!
            valid = {2: 1.0} if o[k0] == 0 else {3: 1.0, 4: 1.8}
            post.append((o, valid))
        return {"family": family, "ops": [0, 1, 2, 3, 4], "pre": pre, "post": post, "causal_key": k0}

    raise ValueError(f"Unknown family: {family}")


# ---------------------------------------------------------------------------
# Suite 3: Cumulative 3-Link Discovery Chain (Milestone D)
# ---------------------------------------------------------------------------

@dataclass
class CumulativeWorld:
    seed: int
    masks: list[int]
    mask_for_mode: list[int]
    route_table: dict[tuple[int, int], int]
    unrelated_table: dict[int, int]

    def sample_episode(self, rng: random.Random) -> dict[str, Any]:
        x = rng.randrange(16)
        b_flag = rng.randrange(2)
        s0_out = _p_rot_l(x)
        mode = _p_parity(s0_out)
        active_mask_idx = self.mask_for_mode[mode]
        masked_val = _p_mask(x, self.masks[active_mask_idx])
        unmasked_val = _p_mask(masked_val, self.masks[active_mask_idx])
        assert unmasked_val == x
        u_bit = unmasked_val & 1
        win_op = self.route_table[(u_bit, b_flag)]
        return {
            "x": x,
            "s0_out": s0_out,
            "mode": mode,
            "active_mask_idx": active_mask_idx,
            "masked_val": masked_val,
            "unmasked_bit": u_bit,
            "b_flag": b_flag,
            "win_op": win_op,
            "unrel_in": rng.randrange(8),
        }


def make_cumulative_world(seed: int, n_masks: int = 8) -> CumulativeWorld:
    rng = random.Random(_det_seed(seed, f"cumulative:{n_masks}"))
    masks = rng.sample(range(1, 16), n_masks)
    m0 = rng.randrange(n_masks)
    m1 = (m0 + 1 + rng.randrange(n_masks - 1)) % n_masks
    perm = [0, 1, 2, 3]
    rng.shuffle(perm)
    route_table = {(0, 0): perm[0], (0, 1): perm[1], (1, 0): perm[2], (1, 1): perm[3]}
    unrelated_table = {i: rng.randrange(4) for i in range(8)}
    return CumulativeWorld(seed=seed, masks=masks, mask_for_mode=[m0, m1], route_table=route_table, unrelated_table=unrelated_table)


# ---------------------------------------------------------------------------
# Suite 4: Path of Least Resistance & Search Graph
# ---------------------------------------------------------------------------

def make_search_benchmark(seed: int) -> dict[str, Any]:
    rng = random.Random(_det_seed(seed, "search"))
    n_branches = 64
    true_branch = rng.randrange(n_branches)
    group = true_branch // 2
    invalid_le = (true_branch + 17) % n_branches
    # Pairwise compatibility energies: make `invalid_le` genuinely lowest energy!
    energies = {b: 1.0 + rng.random() for b in range(n_branches)}
    energies[invalid_le] = 0.01  # deceptive low-energy INVALID trap!
    energies[true_branch] = 0.5
    # Explicit directed graph with cyclic trap u <-> v
    adj = {"start": ["diag", "u"] + [f"b_{b}" for b in range(n_branches)], "u": ["v"], "v": ["u"], "diag": [f"g_{g}" for g in range(32)]}
    for g in range(32):
        adj[f"g_{g}"] = [f"b_{2*g}", f"b_{2*g+1}"]
    return {
        "seed": seed,
        "n_branches": n_branches,
        "branch_cost": 1.0,
        "diag_cost": 10.0,
        "true_branch": true_branch,
        "true_group": group,
        "invalid_low_energy_branch": invalid_le,
        "energies": energies,
        "adj": adj,
    }


# ---------------------------------------------------------------------------
# Suite 5: Scaling Library (100 -> 1,000 -> 10,000 -> 100,000 concepts)
# ZERO label peeking: learners verify candidates via `eval_candidate(rec, x)`.
# ---------------------------------------------------------------------------

def make_scaling_library(n_total: int, seed: int = 95, k_active: int = 8) -> dict[str, Any]:
    rng = random.Random(_det_seed(seed, f"scaling:{n_total}:{k_active}"))
    # Record tuple: (cid, type_in, type_out, guard_tag, cost, truth_mask_4bit, scope_tag)
    # truth_mask_4bit encodes which of the 4 executable test inputs (0..3) the concept satisfies:
    #   0b1111 = valid (target or redundant expensive)
    #   0b0111 = similar-but-wrong (passes 3/4, fails input 3!)
    #   0b1110 = misleading prior (passes 3/4, fails input 0!)
    #   0b0000 = wrong / irrelevant
    # Learners NEVER see any "cls" field — they must call `exec_check(rec)` to test behavior!
    records: list[tuple[int, int, int, int, float, int, int]] = []
    target_id = rng.randrange(k_active)
    for i in range(k_active):
        if i == target_id:
            records.append((i, 0, 1, 0, 1.0, 0b1111, 1))
        elif i % 3 == 0:
            records.append((i, 0, 1, 0, 1.0, 0b0111, 1))   # similar-but-wrong
        elif i % 3 == 1:
            records.append((i, 0, 1, 0, 5.0, 0b1111, 1))   # redundant expensive
        else:
            records.append((i, 0, 1, 0, 0.9, 0b1110, 1))   # misleading prior (cheap, fails input 0!)

    rem = max(0, n_total - k_active)
    next_id = k_active
    ratios = [
        (1, 0.55),  # irrelevant disjoint type_in
        (2, 0.15),  # superficially related (type_in=0, wrong type_out/guard)
        (3, 0.10),  # similar but wrong (passes 3/4)
        (4, 0.08),  # redundant expensive (passes 4/4, cost >= 4.0)
        (5, 0.06),  # misleading prior (cheap, passes 3/4, fails input 0!)
        (6, 0.06),  # stale scope (old scope_tag=0, wrong in current scope_tag=1!)
    ]
    for cls, frac in ratios:
        cnt = int(rem * frac)
        for _ in range(cnt):
            if next_id >= n_total:
                break
            if cls == 1:
                records.append((next_id, 10 + (next_id % 90), 11, 1, 1.0, 0b0000, 1))
            elif cls == 2:
                records.append((next_id, 0, 2 + (next_id % 4), 1 + (next_id % 3), 1.0, 0b0000, 1))
            elif cls == 3:
                records.append((next_id, 0, 1, 0, 1.0, 0b0111, 1))
            elif cls == 4:
                records.append((next_id, 0, 1, 0, 4.0 + (next_id % 3), 0b1111, 1))
            elif cls == 5:
                records.append((next_id, 0, 1, 0, 0.9, 0b1110, 1))
            else:
                records.append((next_id, 0, 1, 0, 1.0, 0b1111, 0))  # stale scope!
            next_id += 1
    while next_id < n_total:
        records.append((next_id, 10 + (next_id % 90), 11, 1, 1.0, 0b0000, 1))
        next_id += 1
    rng.shuffle(records)
    return {
        "n_total": len(records),
        "target_id": target_id,
        "records": records,
        "query_type_in": 0,
        "query_type_out": 1,
        "query_guard": 0,
        "current_scope": 1,
        "max_cost": 2.0,
    }


# ---------------------------------------------------------------------------
# Suite 6: Negative Controls (NC1–NC6)
# ---------------------------------------------------------------------------

def make_negative_controls(seed: int) -> dict[str, Any]:
    rng = random.Random(_det_seed(seed, "negative_controls"))

    def _obs() -> dict[str, int]:
        return {f"a{i}": rng.randrange(2) for i in range(4)}

    nc1 = [(_obs(), rng.randrange(2)) for _ in range(48)]
    nc2 = [({"a0": 0, "a1": 0, "a2": 0, "a3": 0}, 1), ({"a0": 0, "a1": 0, "a2": 1, "a3": 0}, 1)]
    nc2_test = [{"a0": 1, "a1": 0, "a2": 0, "a3": 0}, {"a0": 1, "a1": 1, "a2": 1, "a3": 1}]
    nc3 = []
    for i in range(40):
        o = _obs()
        o["s_cue"] = i & 1
        o["h_par"] = rng.randrange(2)
        nc3.append((o, o["s_cue"]))
    nc4 = []
    for i in range(40):
        o = {"a0": i & 1, "a1": (i >> 1) & 1, "a2": 0, "a3": 0}
        nc4.append((o, rng.randrange(2)))
    nc5_train = []
    for i in range(16):
        b = i & 1
        nc5_train.append(({"a0": b, "a1": b, "a2": (i >> 1) & 1, "a3": (i >> 2) & 1}, b))
    nc5_probe = {"a0": 1, "a1": 0, "a2": 0, "a3": 0}
    nc5_hidden_true = "a1" if rng.randrange(2) else "a0"
    nc6_graph = {"u": ["v"], "v": ["u"]}
    return {
        "NC1_random": nc1,
        "NC2_insufficient": {"train": nc2, "unseen": nc2_test},
        "NC3_irrelevant_history": nc3,
        "NC4_unrepresentable": nc4,
        "NC5_obs_equiv_conflict": {"train": nc5_train, "probe": nc5_probe, "hidden_true": nc5_hidden_true},
        "NC6_cyclic_deadend": nc6_graph,
    }
