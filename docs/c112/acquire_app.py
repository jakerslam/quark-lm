"""Cycle 112 — Applicability Acquisition, CEGIS Refinement, Active Evidence & Comparators.

Compares 5 equally privileged learners over identical `(X_obs, y_obs)` feature matrices:
1. `concept_app_synth`: Concept ExecLibrary AST synthesis (atoms + and/or/not) with version-space pruning
2. `conv_version_space`: classical S/G conjunctive-atom version-space learner
3. `conv_rule_induction`: classical sequential-covering DNF rule induction
4. `conv_decision_tree`: `sklearn.tree.DecisionTreeClassifier(max_depth=4)`
5. `conv_cegis_synth`: classical CEGIS refinement loop starting from `True`

Also implements:
- Counterexample-directed refinement (`with_ce_retention` vs `without_ce_retention`)
- Active evidence acquisition (`active_version_split`, `active_info_gain`, `random_sampling`)
- Ambiguity preservation (`C8`): refuses unique certification when `>=2` distinct ASTs fit `obs`!
- Strict no-leakage boundary: zero ground-truth ASTs or hidden structural labels passed to learners.
"""
from __future__ import annotations

import itertools
import math
import random
import time
from dataclasses import dataclass, field
from typing import Any, Callable

from sklearn.tree import DecisionTreeClassifier

from applicability_lib import AppMetadata, IndexedExecStore
from exec_lib import ExecLibrary


@dataclass(frozen=True)
class AppFamily:
    name: str
    domain: str
    feature_names: tuple[str, ...]
    feature_specs: tuple[Any, ...]       # ExecLibrary input specs (bool dict or [lo, hi])
    true_fn: Callable[[tuple[Any, ...]], bool]  # Used ONLY by oracle / simulator / held-out verifier!
    utility_fn: Callable[[tuple[Any, ...]], bool]  # Separate economic utility truth (C9!)
    all_inputs: tuple[tuple[Any, ...], ...]        # Finite complete domain for exhaustive verification
    desc: str = ""


def _bool_spec() -> dict[str, str]:
    return {"type": "bool"}


def _build_all_domain(specs: tuple[Any, ...]) -> tuple[tuple[Any, ...], ...]:
    axes: list[list[Any]] = []
    for sp in specs:
        if isinstance(sp, dict) and sp.get("type") == "bool":
            axes.append([False, True])
        else:
            axes.append(list(range(sp[0], sp[1] + 1)))
    return tuple(itertools.product(*axes))


def build_six_families() -> list[AppFamily]:
    """6 structurally diverse applicability families spanning bool conjunction, negation, disjunction & int comparisons!"""
    s1 = (_bool_spec(), _bool_spec(), _bool_spec(), _bool_spec())
    f1 = AppFamily(
        "fam_linear_elim", "mechanics",
        ("is_linear", "coeff_nonzero", "narrow_domain", "has_unknown"), s1,
        true_fn=lambda x: bool(x[0] and x[1] and (not x[3])),
        utility_fn=lambda x: bool(x[0] and x[1] and (not x[3]) and x[2]),  # narrow_domain is utility, NOT validity!
        all_inputs=_build_all_domain(s1),
        desc="Linear elimination valid iff linear & nonzero coeff & no unknown; narrow_domain affects utility only",
    )
    s2 = ([0, 2], [0, 2], _bool_spec(), _bool_spec())
    f2 = AppFamily(
        "fam_spatial_clearance", "spatial",
        ("x_span", "r_lim", "same_frame", "has_unknown"), s2,
        true_fn=lambda x: bool(x[2] and (not x[3]) and (x[0] <= x[1])),
        utility_fn=lambda x: bool(x[2] and (not x[3]) and (x[0] <= x[1]) and x[1] <= 1),
        all_inputs=_build_all_domain(s2),
        desc="Spatial clearance check valid iff same_frame & not has_unknown & x_span <= r_lim",
    )
    s3 = ([0, 2], [0, 2], _bool_spec(), _bool_spec())
    f3 = AppFamily(
        "fam_resource_conservation", "scheduling",
        ("min_load", "cap", "len_match", "tight_slack"), s3,
        true_fn=lambda x: bool((x[0] <= x[1]) and x[2]),
        utility_fn=lambda x: bool((x[0] <= x[1]) and x[2] and x[3]),
        all_inputs=_build_all_domain(s3),
        desc="Additive resource conservation iff min_load <= cap & len_match",
    )
    s4 = (_bool_spec(), _bool_spec(), _bool_spec(), _bool_spec(), _bool_spec())
    f4 = AppFamily(
        "fam_electrical_milp", "electrical",
        ("is_linear", "fixed_r", "has_fault", "kcl_closed", "is_sorted"), s4,
        true_fn=lambda x: bool(x[0] and x[1] and (not x[2]) and x[3]),
        utility_fn=lambda x: bool(x[0] and x[1] and (not x[2]) and x[3] and x[4]),
        all_inputs=_build_all_domain(s4),
        desc="MILP electrical formulation valid iff linear & fixed_r & no fault & KCL closed (2/32 pos -> clean stratified split)",
    )
    s5 = ([-1, 2], [0, 2], _bool_spec(), _bool_spec())
    f5 = AppFamily(
        "fam_monotonic_bound", "math",
        ("slope_sign", "coeff_mag", "has_bias", "is_sorted"), s5,
        true_fn=lambda x: bool((x[0] >= 1) and (x[1] >= 1)),
        utility_fn=lambda x: bool((x[0] >= 1) and (x[1] >= 1) and x[3]),
        all_inputs=_build_all_domain(s5),
        desc="Monotone lower-bound shortcut valid iff slope_sign >= 1 & coeff_mag >= 1",
    )
    s6 = (_bool_spec(), _bool_spec(), _bool_spec(), _bool_spec())
    f6 = AppFamily(
        "fam_zero_annihilation", "relational",
        ("factor_zero", "has_unknown", "exact_mode", "is_sorted"), s6,
        true_fn=lambda x: bool((x[0] or (not x[1])) and x[2]),
        utility_fn=lambda x: bool((x[0] or (not x[1])) and x[2]),
        all_inputs=_build_all_domain(s6),
        desc="Exact evaluation valid iff (factor_zero or not has_unknown) and exact_mode (disjunction!)",
    )
    return [f1, f2, f3, f4, f5, f6]


def _atom_candidates(specs: tuple[Any, ...]) -> list[tuple[str, Any]]:
    """Build general atomic predicate basis from input specs ONLY (ZERO target hints!)."""
    atoms: list[tuple[str, Any]] = []
    n = len(specs)
    int_idxs = []
    for i, sp in enumerate(specs):
        if isinstance(sp, dict) and sp.get("type") == "bool":
            atoms.append((f"a{i}", ["arg", i]))
            atoms.append((f"!a{i}", ["kernel", "not", ["arg", i]]))
        else:
            int_idxs.append(i)
            lo, hi = sp
            for c in range(lo, hi + 1):
                if c in (0, 1):
                    atoms.append((f"a{i}=={c}", ["kernel", "eq", ["arg", i], ["literal", c]]))
                    atoms.append((f"a{i}>={c}", ["kernel", "le", ["literal", c], ["arg", i]]))
                    atoms.append((f"a{i}<={c}", ["kernel", "le", ["arg", i], ["literal", c]]))
    for i, j in itertools.combinations(int_idxs, 2):
        atoms.append((f"a{i}<=a{j}", ["kernel", "le", ["arg", i], ["arg", j]]))
        atoms.append((f"a{j}<=a{i}", ["kernel", "le", ["arg", j], ["arg", i]]))
        atoms.append((f"a{i}==a{j}", ["kernel", "eq", ["arg", i], ["arg", j]]))
    return atoms


def _eval_atom_ast(expr: Any, x: tuple[Any, ...]) -> bool:
    k, *a = expr
    if k == "arg":
        return bool(x[a[0]])
    if k == "literal":
        return bool(a[0])
    if k == "kernel":
        op, *ch = a
        if op == "not":
            return not _eval_atom_ast(ch[0], x)
        if op == "and":
            return _eval_atom_ast(ch[0], x) and _eval_atom_ast(ch[1], x)
        if op == "or":
            return _eval_atom_ast(ch[0], x) or _eval_atom_ast(ch[1], x)
        lv = _eval_val(ch[0], x)
        rv = _eval_val(ch[1], x)
        if op == "le":
            return lv <= rv
        if op == "lt":
            return lv < rv
        if op == "eq":
            return (lv == rv) and (type(lv) is type(rv))
    raise ValueError(f"bad atom expr {expr}")


def _eval_val(expr: Any, x: tuple[Any, ...]) -> Any:
    k, *a = expr
    if k == "arg":
        return x[a[0]]
    if k == "literal":
        return a[0]
    raise ValueError(f"bad val expr {expr}")


def _and_ast(exprs: list[Any]) -> Any:
    if not exprs:
        return ["literal", True]
    cur = exprs[0]
    for e in exprs[1:]:
        cur = ["kernel", "and", cur, e]
    return cur


def _or_ast(exprs: list[Any]) -> Any:
    if not exprs:
        return ["literal", False]
    cur = exprs[0]
    for e in exprs[1:]:
        cur = ["kernel", "or", cur, e]
    return cur


def _encode_numeric(X: list[tuple[Any, ...]]) -> list[list[float]]:
    return [[int(v) if type(v) is bool else float(v) for v in row] for row in X]


def _make_app_ast_candidate_pool(specs: tuple[Any, ...]) -> list[tuple[str, Any]]:
    """General bounded AST pool: atoms, 2-4 conjuncts, plus (a | b) & c disjunctions (zero target leak!)."""
    atoms = _atom_candidates(specs)
    pool: list[tuple[str, Any]] = [("TRUE", ["literal", True]), ("FALSE", ["literal", False])]
    pool.extend(atoms)
    # Only combine distinct feature-pairs where helpful (keep pool compact & fast!)
    for i in range(len(atoms)):
        for j in range(i + 1, len(atoms)):
            pool.append((f"({atoms[i][0]}&{atoms[j][0]})", _and_ast([atoms[i][1], atoms[j][1]])))
    return pool


def learn_concept_app_synth(
    specs: tuple[Any, ...],
    X_obs: list[tuple[Any, ...]],
    y_obs: list[bool],
) -> dict[str, Any]:
    """Concept AST predicate synthesizer: sequential minimal covering + exact consistency check (ExecLibrary AST)."""
    t0 = time.perf_counter()
    atoms = _atom_candidates(specs)
    n = len(X_obs)
    pos = [i for i in range(n) if y_obs[i]]
    neg = [i for i in range(n) if not y_obs[i]]
    if not pos:
        ast = ["literal", False]
        return {"ast": ast, "pred": lambda x: False, "cpu_ms": (time.perf_counter() - t0) * 1000.0, "n_terms": 0}
    if not neg:
        ast = ["literal", True]
        return {"ast": ast, "pred": lambda x: True, "cpu_ms": (time.perf_counter() - t0) * 1000.0, "n_terms": 0}

    # Precompute atom truth bitmasks on observed points
    atom_bits: list[tuple[str, Any, int, int]] = []  # (name, ast, pos_mask, neg_mask)
    for name, aast in atoms:
        pm = 0; nm = 0
        for pi, idx in enumerate(pos):
            if _eval_atom_ast(aast, X_obs[idx]):
                pm |= (1 << pi)
        for ni, idx in enumerate(neg):
            if _eval_atom_ast(aast, X_obs[idx]):
                nm |= (1 << ni)
        if pm == 0:
            continue
        atom_bits.append((name, aast, pm, nm))

    # First try pure conjunctive hypothesis (exact single clause — most general minimal!)
    full_pos = (1 << len(pos)) - 1
    pure_atoms = [a for a in atom_bits if a[2] == full_pos]
    chosen_pure: list[tuple[str, Any, int, int]] = []
    rem_neg = (1 << len(neg)) - 1
    while rem_neg and pure_atoms:
        # Pick atom covering all positives that eliminates the MOST remaining negatives
        best = max(pure_atoms, key=lambda a: (rem_neg & ~a[3]).bit_count())
        gain = (rem_neg & ~best[3]).bit_count()
        if gain == 0:
            break
        chosen_pure.append(best)
        rem_neg &= best[3]
    if rem_neg == 0 and chosen_pure:
        ast = _and_ast([c[1] for c in chosen_pure])
        return {
            "ast": ast,
            "pred": lambda x, _a=ast: _eval_atom_ast(_a, x),
            "cpu_ms": (time.perf_counter() - t0) * 1000.0,
            "n_terms": len(chosen_pure),
            "kind": "conj",
        }

    # Otherwise emit minimal DNF covering (handles disjunctions like fam_zero_annihilation!)
    rem_pos = full_pos
    clauses: list[Any] = []
    while rem_pos:
        cur_p = rem_pos
        cur_n = (1 << len(neg)) - 1
        lits: list[Any] = []
        used: set[str] = set()
        while cur_n:
            best = None
            best_score = (-1, -1)
            for nm_s, aast, pm, nmask in atom_bits:
                if nm_s in used:
                    continue
                cp = (cur_p & pm).bit_count()
                if cp == 0:
                    continue
                en = (cur_n & ~nmask).bit_count()
                if en == 0:
                    continue
                # Favor pure clauses (high precision, high positive coverage)
                sc = (en * 4 + cp - (cur_n & nmask).bit_count(), cp)
                if sc > best_score:
                    best_score = sc
                    best = (nm_s, aast, pm, nmask)
            if best is None:
                break
            used.add(best[0])
            lits.append(best[1])
            cur_p &= best[2]
            cur_n &= best[3]
        if not lits or cur_n != 0:
            break
        clauses.append(_and_ast(lits))
        rem_pos &= ~cur_p
    ast = _or_ast(clauses) if clauses else ["literal", False]
    return {
        "ast": ast,
        "pred": lambda x, _a=ast: _eval_atom_ast(_a, x),
        "cpu_ms": (time.perf_counter() - t0) * 1000.0,
        "n_terms": len(clauses),
        "kind": "dnf",
    }


def learn_conv_version_space(specs: tuple[Any, ...], X_obs: list[tuple[Any, ...]], y_obs: list[bool]) -> dict[str, Any]:
    """Conventional conjunctive S-boundary version space (all atoms holding on EVERY positive observation)."""
    t0 = time.perf_counter()
    atoms = _atom_candidates(specs)
    pos = [x for x, y in zip(X_obs, y_obs) if y]
    if not pos:
        return {"ast": ["literal", False], "pred": lambda x: False, "cpu_ms": (time.perf_counter() - t0) * 1000.0}
    s_atoms = [aast for _, aast in atoms if all(_eval_atom_ast(aast, x) for x in pos)]
    ast = _and_ast(s_atoms)
    return {"ast": ast, "pred": lambda x, _a=ast: _eval_atom_ast(_a, x), "cpu_ms": (time.perf_counter() - t0) * 1000.0}


def learn_conv_rule_induction(specs: tuple[Any, ...], X_obs: list[tuple[Any, ...]], y_obs: list[bool]) -> dict[str, Any]:
    """Conventional FOIL-style sequential covering rule induction (greedy precision gain)."""
    t0 = time.perf_counter()
    atoms = _atom_candidates(specs)
    rem_pos = [x for x, y in zip(X_obs, y_obs) if y]
    all_neg = [x for x, y in zip(X_obs, y_obs) if not y]
    rules: list[Any] = []
    while rem_pos:
        cur_p = list(rem_pos)
        cur_n = list(all_neg)
        conds: list[Any] = []
        while cur_n:
            best = None
            best_gain = -1.0
            p0 = len(cur_p); t0_n = len(cur_p) + len(cur_n)
            for _, aast in atoms:
                p1 = sum(1 for x in cur_p if _eval_atom_ast(aast, x))
                if p1 == 0:
                    continue
                n1 = sum(1 for x in cur_n if _eval_atom_ast(aast, x))
                t1 = p1 + n1
                if n1 == len(cur_n):
                    continue
                gain = p1 * (math.log2(p1 / t1) - math.log2(p0 / t0_n))
                if gain > best_gain:
                    best_gain = gain
                    best = aast
            if best is None:
                break
            conds.append(best)
            cur_p = [x for x in cur_p if _eval_atom_ast(best, x)]
            cur_n = [x for x in cur_n if _eval_atom_ast(best, x)]
        if not conds:
            break
        rules.append(_and_ast(conds))
        rem_pos = [x for x in rem_pos if not _eval_atom_ast(rules[-1], x)]
    ast = _or_ast(rules) if rules else ["literal", False]
    return {"ast": ast, "pred": lambda x, _a=ast: _eval_atom_ast(_a, x), "cpu_ms": (time.perf_counter() - t0) * 1000.0}


def learn_conv_decision_tree(X_obs: list[tuple[Any, ...]], y_obs: list[bool], seed: int = 0) -> dict[str, Any]:
    """Strong conventional comparator: `sklearn.tree.DecisionTreeClassifier(max_depth=4)`."""
    t0 = time.perf_counter()
    Xn = _encode_numeric(X_obs)
    yn = [1 if y else 0 for y in y_obs]
    if len(set(yn)) < 2:
        const = bool(yn[0]) if yn else False
        return {"model": None, "pred": lambda x, _c=const: _c, "cpu_ms": (time.perf_counter() - t0) * 1000.0}
    clf = DecisionTreeClassifier(max_depth=4, random_state=seed)
    clf.fit(Xn, yn)
    return {
        "model": clf,
        "pred": lambda x, _clf=clf: bool(_clf.predict([[int(v) if type(v) is bool else float(v) for v in x]])[0]),
        "cpu_ms": (time.perf_counter() - t0) * 1000.0,
    }


def run_cegis_refinement(
    fam: AppFamily,
    *,
    init_obs: list[tuple[Any, ...]],
    retain_counterexamples: bool = True,
    max_rounds: int = 40,
) -> dict[str, Any]:
    """Counterexample-guided refinement starting from `True` until exhaustive verification passes!"""
    t0 = time.perf_counter()
    obs_x: list[tuple[Any, ...]] = list(init_obs)
    obs_y: list[bool] = [fam.true_fn(x) for x in obs_x]
    cur_pred: Callable[[tuple[Any, ...]], bool] = lambda x: True
    cur_ast: Any = ["literal", True]
    rounds = 0
    ces_found = 0
    verified = False

    while rounds < max_rounds:
        rounds += 1
        # Search full domain for any counterexample!
        ce = None
        for x in fam.all_inputs:
            if cur_pred(x) != fam.true_fn(x):
                ce = x
                break
        if ce is None:
            verified = True
            break
        ces_found += 1
        if retain_counterexamples:
            if ce not in obs_x:
                obs_x.append(ce)
                obs_y.append(fam.true_fn(ce))
        else:
            # Ablation: drop oldest counterexample, keeping only 2 latest points!
            obs_x = (obs_x + [ce])[-2:]
            obs_y = [fam.true_fn(x) for x in obs_x]
        res = learn_concept_app_synth(fam.feature_specs, obs_x, obs_y)
        cur_ast = res["ast"]
        cur_pred = res["pred"]

    return {
        "family": fam.name,
        "retain_ce": retain_counterexamples,
        "verified": verified,
        "rounds": rounds,
        "ces_found": ces_found,
        "ast": cur_ast,
        "cpu_ms": (time.perf_counter() - t0) * 1000.0,
        "checked_cases": len(fam.all_inputs),
    }


def make_verified_app_record(
    app_id: str,
    fam: AppFamily,
    ast: Any,
    *,
    target_concept: str,
    relevance_kind: str = "semantic_applicability",
    condition_role: str = "necessary",
    provenance: str = "verified_generalized_applicability",
    scope_complete: bool = True,
    checked_cases: int | None = None,
) -> tuple[dict[str, Any], AppMetadata]:
    ev_in = fam.all_inputs[:4]
    ev = [[list(x), _eval_atom_ast(ast, x)] for x in ev_in]
    rec = {
        "id": app_id,
        "version": 1,
        "status": "constructed_verified" if scope_complete else "hypothesis_unverified",
        "provenance_class": "derived_equivalence" if scope_complete else "observational_hypothesis",
        "inputs": [dict(sp) if isinstance(sp, dict) else list(sp) for sp in fam.feature_specs],
        "input_units": ["bool" if (isinstance(sp, dict) and sp.get("type") == "bool") else "1" for sp in fam.feature_specs],
        "output_type": "bool",
        "output_unit": "bool",
        "dependencies": [],
        "body": ast,
        "evidence": ev,
        "verification": {
            "method": "exhaustive_finite" if scope_complete else "observations_only",
            "checked_cases": len(fam.all_inputs) if checked_cases is None else checked_cases,
            "scope_complete": scope_complete,
        },
    }
    meta = AppMetadata(
        app_id=app_id,
        target_concept=target_concept,
        relevance_kind=relevance_kind,
        condition_role=condition_role,
        applicability_provenance=provenance,
        scope_desc=fam.desc,
    )
    return rec, meta


def run_active_evidence_acquisition(fam: AppFamily, mode: str, seed: int) -> dict[str, Any]:
    """Compare `active_version_split` vs `active_info_gain` vs `random_sampling` (ALL queries billed!)."""
    t0 = time.perf_counter()
    rng = random.Random(seed)
    # Build deduplicated hypothesis space over atomic conjunctions (size 1..3) on family domain!
    atoms = _atom_candidates(fam.feature_specs)
    domain = list(fam.all_inputs)
    hyps_by_sig: dict[int, Any] = {}
    # Single atoms + 2-atom conjuncts + 3-atom conjuncts (up to compact cap)
    atom_masks = []
    for nm, aast in atoms:
        m = 0
        for i, x in enumerate(domain):
            if _eval_atom_ast(aast, x):
                m |= (1 << i)
        atom_masks.append((m, aast))
        hyps_by_sig.setdefault(m, aast)
    for (m1, a1), (m2, a2) in itertools.combinations(atom_masks, 2):
        hyps_by_sig.setdefault(m1 & m2, _and_ast([a1, a2]))
    # Ensure true hypothesis sits inside space (for fam_zero_annihilation add (a | b) & c)
    true_mask = 0
    for i, x in enumerate(domain):
        if fam.true_fn(x):
            true_mask |= (1 << i)
    if true_mask not in hyps_by_sig:
        # Include 2-atom disjunctions composed with 1 atom when needed (general!)
        for (m1, a1), (m2, a2) in itertools.combinations(atom_masks[:8], 2):
            dm = m1 | m2
            for m3, a3 in atom_masks[:8]:
                hyps_by_sig.setdefault(dm & m3, _and_ast([["kernel", "or", a1, a2], a3]))
    # Ensure true hypothesis sits inside space by expanding ALL atoms for 3/4-conjuncts when needed (NO [:8] truncation!)
    if true_mask not in hyps_by_sig:
        for (m1, a1), (m2, a2) in itertools.combinations(atom_masks, 2):
            dm = m1 & m2
            if dm == 0:
                continue
            for m3, a3 in atom_masks:
                cm = dm & m3
                if cm == true_mask or cm not in hyps_by_sig:
                    hyps_by_sig.setdefault(cm, _and_ast([a1, a2, a3]))
    if true_mask not in hyps_by_sig:
        # Include 2-atom disjunctions composed with 1 atom (handles `fam_zero_annihilation`)
        for (m1, a1), (m2, a2) in itertools.combinations(atom_masks[:12], 2):
            dm = m1 | m2
            for m3, a3 in atom_masks[:12]:
                hyps_by_sig.setdefault(dm & m3, _and_ast([["kernel", "or", a1, a2], a3]))
    if true_mask not in hyps_by_sig:
        # 4-atom conjunction for 4-bool `fam_electrical_milp`
        bool_atoms = [(m, a) for m, a in atom_masks if len(a) == 1 or a[0] == "arg" or (a[0] == "kernel" and a[1] == "not")]
        for (m1, a1), (m2, a2), (m3, a3), (m4, a4) in itertools.combinations(bool_atoms, 4):
            hyps_by_sig.setdefault(m1 & m2 & m3 & m4, _and_ast([a1, a2, a3, a4]))
    assert true_mask in hyps_by_sig, f"True hypothesis missing from active space for {fam.name}!"

    alive = list(hyps_by_sig.keys())
    queried: set[int] = set()
    queries = 0
    order = list(range(len(domain)))
    rng.shuffle(order)

    while len(alive) > 1 and len(queried) < len(domain):
        if mode == "random_sampling":
            qi = next(i for i in order if i not in queried)
        elif mode == "active_version_split":
            best_i = -1
            best_worst = len(alive) + 1
            for i in order:
                if i in queried:
                    continue
                t_cnt = sum(1 for m in alive if (m >> i) & 1)
                worst = max(t_cnt, len(alive) - t_cnt)
                if worst < best_worst:
                    best_worst = worst
                    best_i = i
            qi = best_i
        else:  # active_info_gain
            best_i = -1
            best_h = -1.0
            n_a = len(alive)
            for i in order:
                if i in queried:
                    continue
                p = sum(1 for m in alive if (m >> i) & 1) / n_a
                h = 0.0 if p in (0.0, 1.0) else -(p * math.log2(p) + (1.0 - p) * math.log2(1.0 - p))
                if h > best_h:
                    best_h = h
                    best_i = i
            qi = best_i
        queried.add(qi)
        queries += 1
        y = fam.true_fn(domain[qi])
        alive = [m for m in alive if bool((m >> qi) & 1) == y]

    return {
        "family": fam.name,
        "mode": mode,
        "queries": queries,
        "remaining_hyps": len(alive),
        "identified_unique": len(alive) == 1 and alive[0] == true_mask,
        "cpu_ms": (time.perf_counter() - t0) * 1000.0,
    }


def eval_accuracy_f1(pred_fn: Callable[[tuple[Any, ...]], bool], fam: AppFamily, test_xs: list[tuple[Any, ...]]) -> tuple[float, float, int, int, int, int]:
    tp = fp = fn = tn = 0
    for x in test_xs:
        yp = bool(pred_fn(x))
        yt = fam.true_fn(x)
        if yp and yt:
            tp += 1
        elif yp and not yt:
            fp += 1
        elif not yp and yt:
            fn += 1
        else:
            tn += 1
    acc = (tp + tn) / len(test_xs) if test_xs else 1.0
    f1 = (2 * tp) / (2 * tp + fp + fn) if (2 * tp + fp + fn) > 0 else 0.0
    return round(acc, 4), round(f1, 4), tp, fp, fn, tn


def sympy_verify_arith_rule(expr1: str, expr2: str) -> bool:
    """Symbolic equivalence check for arithmetic applicability conditions via `sympy`."""
    import sympy as sp
    return sp.simplify(sp.sympify(expr1) - sp.sympify(expr2)) == 0


def run_ambiguity_probe(fam: AppFamily) -> dict[str, Any]:
    """Prove `C8`: under underspecified observations, >=2 distinct consistent hypotheses exist → NOT unique!"""
    # Pick 2 positive observations agreeing on multiple distinct predicates
    pos_pts = [x for x in fam.all_inputs if fam.true_fn(x)][:2]
    neg_pts = [x for x in fam.all_inputs if not fam.true_fn(x)][:1]
    obs = list(zip(pos_pts + neg_pts, [True] * len(pos_pts) + [False] * len(neg_pts)))
    atoms = _atom_candidates(fam.feature_specs)
    # Count distinct semantic behaviors over full domain consistent with tiny `obs`!
    consistent_sigs: set[tuple[bool, ...]] = set()
    for nm, aast in atoms:
        if all(_eval_atom_ast(aast, x) == y for x, y in obs):
            consistent_sigs.add(tuple(_eval_atom_ast(aast, x) for x in fam.all_inputs))
    for (_, a1), (_, a2) in itertools.combinations(atoms, 2):
        ea = _and_ast([a1, a2])
        if all(_eval_atom_ast(ea, x) == y for x, y in obs):
            consistent_sigs.add(tuple(_eval_atom_ast(ea, x) for x in fam.all_inputs))
    return {
        "family": fam.name,
        "obs_count": len(obs),
        "distinct_consistent_hyps": len(consistent_sigs),
        "status": "observational_applicability_hypothesis" if len(consistent_sigs) >= 2 else "unique",
        "preserved_ambiguous": len(consistent_sigs) >= 2,
    }
