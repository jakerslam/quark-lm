"""Procedural multi-world causal reasoning generator (Genesis III Phase 2).

Supports monotonic conjunctions, signed conjunctions (with NOT), disjunctive DNF rules,
strict OOD combination holdouts, counterfactual pairs, and identifiability verification.
"""

from dataclasses import dataclass
import random


WORLD_ROLES: tuple[tuple[str, ...], ...] = (
    ("prim:sphere", "prim:cube", "prim:cylinder"),
    ("prim:hollow", "prim:solid_filled"),
    ("prim:elastic", "prim:rigid", "prim:brittle"),
    ("prim:lightweight", "prim:heavy"),
    ("prim:closed_boundary", "prim:open_boundary"),
    ("prim:red", "prim:blue", "prim:orange"),
)


@dataclass(frozen=True)
class CausalRuleDef:
    query_name: str
    clauses: tuple[tuple[frozenset[str], frozenset[str]], ...]  # OR of (pos_set, neg_set)

    def evaluate(self, prims: set[str] | frozenset[str]) -> int:
        return int(any(pos.issubset(prims) and neg.isdisjoint(prims) for pos, neg in self.clauses))


@dataclass(frozen=True)
class CausalWorld:
    world_id: int
    rules: tuple[CausalRuleDef, ...]
    held_out_combos: frozenset[tuple[str, str]]


@dataclass(frozen=True)
class CausalSample:
    primitives: tuple[str, ...]
    query_id: int
    query_name: str
    label: int
    split: str  # "train", "iid", "ood", "counterfactual"


def build_procedural_causal_world(world_id: int = 0) -> CausalWorld:
    """Create a deterministic procedural world containing monotonic, signed, and DNF rules."""
    rng = random.Random(7000 + world_id * 37)
    s = list(WORLD_ROLES[0])
    i = list(WORLD_ROLES[1])
    m = list(WORLD_ROLES[2])
    w = list(WORLD_ROLES[3])
    b = list(WORLD_ROLES[4])
    rng.shuffle(s)
    rng.shuffle(i)
    rng.shuffle(m)
    rng.shuffle(w)
    rng.shuffle(b)

    rules = (
        # Monotonic conjunction (2-lit)
        CausalRuleDef("q_mono", ((frozenset({i[0], w[0]}), frozenset()),)),
        # Signed conjunction (pos AND NOT neg)
        CausalRuleDef("q_signed", ((frozenset({m[0]}), frozenset({b[1]})),)),
        # 3-lit monotonic conjunction
        CausalRuleDef("q_triple", ((frozenset({i[0], b[0], w[0]}), frozenset()),)),
        # Disjunctive / DNF: (shape0 AND mat1) OR (shape1 AND mat1)
        CausalRuleDef(
            "q_dnf",
            (
                (frozenset({s[0], m[1]}), frozenset()),
                (frozenset({s[1], m[1]}), frozenset()),
            ),
        ),
    )
    # Hold out unseen (shape, material) pairs that NEVER appear in training scenes
    held_out = frozenset({(s[2], m[0]), (s[0], m[2])})
    return CausalWorld(world_id=world_id, rules=rules, held_out_combos=held_out)


def generate_causal_world_dataset(
    world: CausalWorld,
    n_train: int = 400,
    n_iid: int = 160,
    n_ood: int = 160,
    seed: int = 42,
) -> list[CausalSample]:
    """Generate balanced train / IID / OOD splits with strict (shape, material) holdout."""
    rng = random.Random(seed)
    all_objs: list[tuple[str, ...]] = []
    for sh in WORLD_ROLES[0]:
        for inte in WORLD_ROLES[1]:
            for mat in WORLD_ROLES[2]:
                for wt in WORLD_ROLES[3]:
                    for bd in WORLD_ROLES[4]:
                        col = rng.choice(WORLD_ROLES[5])
                        all_objs.append((sh, inte, mat, wt, bd, col))

    train_pool: list[CausalSample] = []
    ood_pool: list[CausalSample] = []
    for obj in all_objs:
        is_ood = (obj[0], obj[2]) in world.held_out_combos
        pset = set(obj)
        for qid, rule in enumerate(world.rules):
            sample = CausalSample(obj, qid, rule.query_name, rule.evaluate(pset), "ood" if is_ood else "train")
            (ood_pool if is_ood else train_pool).append(sample)

    def _balanced(pool: list[CausalSample], k: int, split_name: str) -> list[CausalSample]:
        pos = [s for s in pool if s.label == 1]
        neg = [s for s in pool if s.label == 0]
        if not pos or not neg:
            return []
        rng.shuffle(pos)
        rng.shuffle(neg)
        half = k // 2
        out = []
        for idx in range(half):
            p = pos[idx % len(pos)]
            n = neg[idx % len(neg)]
            out.append(CausalSample(p.primitives, p.query_id, p.query_name, 1, split_name))
            out.append(CausalSample(n.primitives, n.query_id, n.query_name, 0, split_name))
        rng.shuffle(out)
        return out

    rng.shuffle(train_pool)
    split_pt = max(1, int(0.75 * len(train_pool)))
    tr_sub, iid_sub = train_pool[:split_pt], train_pool[split_pt:]
    return [
        *_balanced(tr_sub, n_train, "train"),
        *_balanced(iid_sub, n_iid, "iid"),
        *_balanced(ood_pool, n_ood, "ood"),
    ]


def check_rule_identifiability(world: CausalWorld) -> dict:
    """Verify every query rule has both positive and negative examples in non-OOD objects."""
    report = {}
    for qid, rule in enumerate(world.rules):
        pos = neg = 0
        for sh in WORLD_ROLES[0]:
            for inte in WORLD_ROLES[1]:
                for mat in WORLD_ROLES[2]:
                    if (sh, mat) in world.held_out_combos:
                        continue
                    for wt in WORLD_ROLES[3]:
                        for bd in WORLD_ROLES[4]:
                            val = rule.evaluate({sh, inte, mat, wt, bd})
                            pos += val
                            neg += 1 - val
        report[rule.query_name] = {"train_pos": pos, "train_neg": neg, "identifiable": bool(pos > 0 and neg > 0)}
    return report
