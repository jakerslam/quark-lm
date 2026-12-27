"""Expanded finite-domain rule families, functional equivalence, identifiability & active selection (Genesis III.1 Phases 4-5)."""

from dataclasses import dataclass
import itertools
import random


DOMAIN_PROPS = (
    "prop:A",
    "prop:B",
    "prop:C",
    "prop:D",
    "prop:E",
    "prop:F",
)


@dataclass(frozen=True)
class DNFClause:
    pos: frozenset[int]
    neg: frozenset[int]

    def eval_vec(self, x: tuple[int, ...]) -> bool:
        return all(x[i] == 1 for i in self.pos) and all(x[i] == 0 for i in self.neg)


@dataclass(frozen=True)
class FiniteRule:
    name: str
    family: str
    clauses: tuple[DNFClause, ...]

    def eval_vec(self, x: tuple[int, ...]) -> int:
        return int(any(c.eval_vec(x) for c in self.clauses))


def enumerate_binary_domain(n_bits: int = 6) -> list[tuple[int, ...]]:
    """Enumerate all 2^n_bits unique binary feature assignments (exact finite domain)."""
    return list(itertools.product((0, 1), repeat=n_bits))


def build_rule_families() -> list[FiniteRule]:
    """Six structurally distinct rule families including non-linearly-separable XOR & DNF."""
    return [
        FiniteRule("mono_AB", "monotonic", (DNFClause(frozenset({0, 1}), frozenset()),)),
        FiniteRule("signed_A_notB", "signed", (DNFClause(frozenset({0}), frozenset({1})),)),
        FiniteRule("triple_AB_notC", "signed_3lit", (DNFClause(frozenset({0, 1}), frozenset({2})),)),
        FiniteRule(
            "dnf_AB_or_CD",
            "dnf",
            (
                DNFClause(frozenset({0, 1}), frozenset()),
                DNFClause(frozenset({2, 3}), frozenset()),
            ),
        ),
        FiniteRule(
            "xor_AB",
            "xor",
            (
                DNFClause(frozenset({0}), frozenset({1})),
                DNFClause(frozenset({1}), frozenset({0})),
            ),
        ),
        FiniteRule(
            "exception_AnotB_or_CD",
            "exception",
            (
                DNFClause(frozenset({0}), frozenset({1})),
                DNFClause(frozenset({2, 3}), frozenset()),
            ),
        ),
    ]


def functional_equivalence(
    truth_fn_a,
    truth_fn_b,
    domain: list[tuple[int, ...]],
) -> dict:
    """Compare two rules exhaustively across every input in the finite domain."""
    hits = 0
    counterexamples = 0
    for x in domain:
        va = int(truth_fn_a(x))
        vb = int(truth_fn_b(x))
        if va == vb:
            hits += 1
        else:
            counterexamples += 1
    acc = hits / max(1, len(domain))
    return {
        "exact_functional_equiv": counterexamples == 0,
        "functional_accuracy": round(acc, 4),
        "counterexamples": counterexamples,
        "domain_size": len(domain),
    }


def enumerate_candidate_rules_bounded(n_bits: int = 6, max_lits: int = 2) -> list[FiniteRule]:
    """Enumerate all 1- and 2-literal signed conjunctive candidate rules for identifiability."""
    cands: list[FiniteRule] = []
    for k in range(1, max_lits + 1):
        for idxs in itertools.combinations(range(n_bits), k):
            for signs in itertools.product((0, 1), repeat=k):
                pos = frozenset(i for i, s in zip(idxs, signs) if s == 1)
                neg = frozenset(i for i, s in zip(idxs, signs) if s == 0)
                cands.append(FiniteRule(f"c_{pos}_{neg}", "cand", (DNFClause(pos, neg),)))
    return cands


def check_identifiability_against_observations(
    observations: list[tuple[tuple[int, ...], int]],
    candidates: list[FiniteRule],
    domain: list[tuple[int, ...]],
) -> dict:
    """Count candidate rules & distinct functional equivalence classes compatible with data."""
    compat = [
        c for c in candidates if all(c.eval_vec(x) == y for x, y in observations)
    ]
    # Group compatible rules by their truth table over the full domain
    tables = {tuple(c.eval_vec(x) for x in domain) for c in compat}
    return {
        "compatible_rules": len(compat),
        "functional_equiv_classes": len(tables),
        "identifiable": len(tables) == 1,
    }


def select_observations(
    rule: FiniteRule,
    domain: list[tuple[int, ...]],
    k: int,
    strategy: str = "random",
    seed: int = 0,
    candidates: list[FiniteRule] | None = None,
) -> list[tuple[tuple[int, ...], int]]:
    """Select `k` unique observations using random, balanced, counterfactual, or info_gain."""
    rng = random.Random(seed)
    pool = list(domain)
    if strategy == "random":
        chosen = rng.sample(pool, min(k, len(pool)))
        return [(x, rule.eval_vec(x)) for x in chosen]

    if strategy == "balanced":
        pos = [x for x in pool if rule.eval_vec(x) == 1]
        neg = [x for x in pool if rule.eval_vec(x) == 0]
        rng.shuffle(pos)
        rng.shuffle(neg)
        out: list[tuple[tuple[int, ...], int]] = []
        half = k // 2
        for x in pos[:half]:
            out.append((x, 1))
        for x in neg[: k - len(out)]:
            out.append((x, 0))
        return out

    if strategy == "counterfactual":
        # Pick positive seeds paired with Hamming-distance-1 flipped negatives when available
        pos = [x for x in pool if rule.eval_vec(x) == 1]
        rng.shuffle(pos)
        used: set[tuple[int, ...]] = set()
        out = []
        for xp in pos:
            if len(out) >= k:
                break
            if xp in used:
                continue
            # Find a single-bit flip that changes the label!
            flipped = None
            for bi in range(len(xp)):
                cand = list(xp)
                cand[bi] = 1 - cand[bi]
                ct = tuple(cand)
                if ct not in used and rule.eval_vec(ct) != rule.eval_vec(xp):
                    flipped = ct
                    break
            if flipped is not None:
                out.append((xp, rule.eval_vec(xp)))
                used.add(xp)
                if len(out) < k:
                    out.append((flipped, rule.eval_vec(flipped)))
                    used.add(flipped)
        # Fill remainder randomly if needed
        rem = [x for x in pool if x not in used]
        rng.shuffle(rem)
        for x in rem[: max(0, k - len(out))]:
            out.append((x, rule.eval_vec(x)))
        return out

    if strategy == "info_gain":
        # Version-space halving: pick the observation splitting compatible candidates closest to 50/50
        cands = list(candidates) if candidates is not None else enumerate_candidate_rules_bounded(len(domain[0]), 2)
        used_set: set[tuple[int, ...]] = set()
        out = []
        for _ in range(min(k, len(pool))):
            if len(cands) <= 1:
                break
            best_x = None
            best_score = -1.0
            for x in pool:
                if x in used_set:
                    continue
                pos_c = sum(c.eval_vec(x) for c in cands)
                neg_c = len(cands) - pos_c
                # Balance score maximized when pos_c == neg_c
                score = float(min(pos_c, neg_c))
                if score > best_score:
                    best_score = score
                    best_x = x
            if best_x is None:
                break
            y = rule.eval_vec(best_x)
            out.append((best_x, y))
            used_set.add(best_x)
            cands = [c for c in cands if c.eval_vec(best_x) == y]
        return out

    raise ValueError(f"Unknown strategy: {strategy}")
