"""Cycle 112 — Hardened Executable Applicability Store (`IndexedExecStore`).

Extends Cycle 111's `ExecLibrary` verbatim (ZERO second authoritative representation!).
Post-audit hardened:
- `set`-backed O(1) secondary indexes (`by_signature`, `by_rel_tag`, `by_objective`, `by_verified_app`, `by_hyp_app`).
- `bulk_load_fast` runs `_validate_record_meta`, rejects duplicate IDs, deepcopies caller dicts,
  and stages atomically so errors never leave partial unverified records.
- `from_json_bundle` validates ALL `AppMetadata` (`C1`, `C9`) and record metadata even when `skip_reverify=True`.
- `revise()` enforces applicability bool/bool & verification invariants, refreshes `by_signature`,
  and re-indexes reverified predicates back into `by_verified_app` and `pool_state="active"`.
- `classify_activation` blocks `observations_only`/`finite_spot_check` from `excluded_verified`,
  respects `pool_state == "dormant"`, keeps unverified hypotheses `"unresolved"`, and uses `by_hyp_app` index.
"""
from __future__ import annotations

import copy
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

C111_DIR = Path(__file__).resolve().parent.parent / "c111"
if str(C111_DIR) not in sys.path:
    sys.path.insert(0, str(C111_DIR))

from exec_lib import AUTH_STATUSES, ExecLibrary, _validate_record_meta, record_digest  # type: ignore[import-not-found]

RELEVANCE_KINDS = ("semantic_applicability", "objective_relevance", "computational_utility")
CONDITION_ROLES = ("necessary", "sufficient", "necessary_for_objective", "sufficient_guarantee", "empirical_utility")
APP_PROVENANCES = (
    "supplied_semantic_restriction",
    "supplied_algorithm_applicability",
    "instance_verified_applicability",
    "derived_applicability",
    "observational_applicability_hypothesis",
    "verified_generalized_applicability",
    "empirical_economic_preference",
)
FAILURE_KINDS = (
    "invalid_application",
    "valid_irrelevant",
    "valid_expensive",
    "insufficient_knowledge",
    "budget_exhausted",
    "failed_verification",
    "incomplete_observations",
)
ACTIVATION_STATES = ("activated_now", "deferred", "excluded_verified", "unresolved")
_NON_EXCLUSION_METHODS = ("observations_only", "finite_spot_check")


@dataclass
class AppMetadata:
    app_id: str
    target_concept: str
    relevance_kind: str
    condition_role: str
    applicability_provenance: str
    scope_desc: str = ""
    objective_tag: str = "*"
    economic_observations: dict[str, float] = field(default_factory=dict)

    def validate(self) -> None:
        if self.relevance_kind not in RELEVANCE_KINDS:
            raise ValueError(f"Invalid relevance_kind: {self.relevance_kind}")
        if self.condition_role not in CONDITION_ROLES:
            raise ValueError(f"Invalid condition_role: {self.condition_role}")
        if self.applicability_provenance not in APP_PROVENANCES:
            raise ValueError(f"Invalid applicability_provenance: {self.applicability_provenance}")
        # Strict C9 separation: economic preference / utility may NEVER claim exclusion or validity guarantee roles!
        if self.relevance_kind == "computational_utility" and self.condition_role != "empirical_utility":
            raise ValueError(f"C9 violation: computational_utility only permits empirical_utility, got {self.condition_role}")
        if self.applicability_provenance == "empirical_economic_preference" and self.condition_role != "empirical_utility":
            raise ValueError(f"C9 violation: empirical_economic_preference only permits empirical_utility, got {self.condition_role}")
        # Strict C1 separation: observational hypothesis may NEVER claim exclusion/necessary role!
        if self.applicability_provenance == "observational_applicability_hypothesis" and self.condition_role in ("necessary", "necessary_for_objective", "sufficient_guarantee"):
            raise ValueError(f"C1 violation: observational hypothesis cannot hold authoritative role {self.condition_role}")


def _validate_app_rec_contract(rec: dict[str, Any], *, require_complete: bool = True) -> None:
    if rec.get("output_type") != "bool" or rec.get("output_unit") != "bool":
        raise ValueError(f"Applicability record {rec.get('id')} must return strict bool/bool")
    if require_complete:
        ver = rec.get("verification", {})
        if ver.get("scope_complete") is not True:
            raise ValueError(f"C1 violation: applicability {rec.get('id')} requires scope_complete=True")
        if ver.get("method") in _NON_EXCLUSION_METHODS:
            raise ValueError(f"C1 violation: method={ver.get('method')} cannot be authoritative applicability")


class IndexedExecStore:
    """Single authoritative `ExecLibrary` wrapped with O(1) set-backed exact-scope & applicability indexes."""

    def __init__(self, lib: ExecLibrary | None = None) -> None:
        self.lib = lib if lib is not None else ExecLibrary()
        self.app_meta: dict[str, AppMetadata] = {}
        self.pool_state: dict[str, str] = {}  # concept_id -> active | dormant | invalidated
        # Set-backed incremental secondary indexes (O(1) add/remove!)
        self.by_signature: dict[tuple[Any, ...], set[str]] = {}
        self.by_rel_tag: dict[str, set[str]] = {}
        self.by_objective: dict[str, set[str]] = {}
        self.by_dependency: dict[str, set[str]] = {}
        self.by_verified_app: dict[str, set[str]] = {}
        self.by_hyp_app: dict[str, set[str]] = {}
        self.by_concept_tags: dict[str, tuple[str, str]] = {}
        self.by_concept_sig: dict[str, tuple[Any, ...]] = {}
        self.utility_score: dict[str, float] = {}
        if self.lib.records:
            self.rebuild_indexes()

    @staticmethod
    def signature_of(rec: dict[str, Any]) -> tuple[Any, ...]:
        in_u = tuple(rec.get("input_units", ("1",) * len(rec["inputs"])))
        return (len(rec["inputs"]), in_u, rec.get("output_type", "int"), rec.get("output_unit", "1"))

    def _index_remove(self, cid: str) -> None:
        old_sig = self.by_concept_sig.pop(cid, None)
        if old_sig is not None and old_sig in self.by_signature:
            self.by_signature[old_sig].discard(cid)
        old_tags = self.by_concept_tags.get(cid)
        if old_tags is not None:
            rt, ot = old_tags
            if rt in self.by_rel_tag:
                self.by_rel_tag[rt].discard(cid)
            if ot in self.by_objective:
                self.by_objective[ot].discard(cid)

    def _index_add(self, cid: str, rec: dict[str, Any], rel_tag: str = "generic", objective_tag: str = "*") -> None:
        self._index_remove(cid)
        sig = self.signature_of(rec)
        self.by_signature.setdefault(sig, set()).add(cid)
        self.by_rel_tag.setdefault(rel_tag, set()).add(cid)
        self.by_objective.setdefault(objective_tag, set()).add(cid)
        self.by_concept_sig[cid] = sig
        self.by_concept_tags[cid] = (rel_tag, objective_tag)
        for dep in rec.get("dependencies", ()):
            self.by_dependency.setdefault(dep, set()).add(cid)
        self.pool_state[cid] = "active" if rec.get("status") in AUTH_STATUSES else "invalidated"

    def rebuild_indexes(self) -> None:
        self.by_signature.clear()
        self.by_rel_tag.clear()
        self.by_objective.clear()
        self.by_dependency.clear()
        self.by_verified_app.clear()
        self.by_hyp_app.clear()
        self.by_concept_sig.clear()
        for cid, rec in self.lib.records.items():
            rt, ot = self.by_concept_tags.get(cid, (rec.get("rel_tag", "generic"), rec.get("objective_tag", "*")))
            self._index_add(cid, rec, rt, ot)
        for aid, meta in self.app_meta.items():
            rec = self.lib.records.get(aid)
            if rec is not None and rec.get("status") in AUTH_STATUSES:
                self.by_verified_app.setdefault(meta.target_concept, set()).add(aid)
            elif aid in self.lib.hypotheses:
                self.by_hyp_app.setdefault(meta.target_concept, set()).add(aid)

    def register_concept(self, rec: dict[str, Any], *, rel_tag: str = "generic", objective_tag: str = "*") -> None:
        self.lib.import_records([rec], allow_constructed=True)
        self._index_add(rec["id"], self.lib.records[rec["id"]], rel_tag, objective_tag)

    def bulk_load_fast(self, records: list[dict[str, Any]], tags: dict[str, tuple[str, str]] | None = None) -> None:
        """Atomic validated batch loader (strict meta + duplicate check + deepcopy + single-pass verify!)."""
        seen: set[str] = set()
        staged_lib = ExecLibrary()
        staged_lib.records = dict(self.lib.records)
        new_recs: list[dict[str, Any]] = []
        for item in records:
            cid = item["id"]
            if cid in seen or cid in self.lib.records:
                raise ValueError(f"Duplicate concept id in bulk_load_fast: {cid}")
            seen.add(cid)
            rec = copy.deepcopy(item)
            _validate_record_meta(cid, rec, allow_constructed=True)
            staged_lib.records[cid] = rec
            new_recs.append(rec)
        staged_lib._rebuild_dependents()
        for rec in new_recs:
            cid = rec["id"]
            staged_lib.check_shape(cid, ())
            staged_lib._verify_record_evidence(cid, rec)
        # Commit atomically only after ALL records pass!
        self.lib.records = staged_lib.records
        self.lib._dependents = staged_lib._dependents
        for rec in new_recs:
            cid = rec["id"]
            rt, ot = (tags[cid] if tags and cid in tags else (rec.get("rel_tag", "generic"), rec.get("objective_tag", "*")))
            self._index_add(cid, rec, rt, ot)

    def register_applicability(
        self,
        rec: dict[str, Any],
        meta: AppMetadata,
        *,
        authoritative: bool = True,
    ) -> None:
        """Register an executable applicability predicate as an ordinary record inside `ExecLibrary`."""
        meta.validate()
        if meta.app_id != rec["id"]:
            raise ValueError(f"AppMetadata id mismatch: {meta.app_id} vs {rec['id']}")
        _validate_app_rec_contract(rec, require_complete=authoritative)
        if authoritative:
            _validate_record_meta(rec["id"], rec, allow_constructed=True)
            if meta.applicability_provenance == "observational_applicability_hypothesis":
                raise ValueError("C1 violation: observational hypothesis cannot be authoritative!")
            self.lib.import_records([rec], allow_constructed=True)
            self.lib.hypotheses.pop(rec["id"], None)
            self.by_hyp_app.get(meta.target_concept, set()).discard(rec["id"])
            self._index_add(rec["id"], self.lib.records[rec["id"]], "applicability", meta.objective_tag)
            self.by_verified_app.setdefault(meta.target_concept, set()).add(rec["id"])
        else:
            if rec["id"] in self.lib.records and self.lib.records[rec["id"]].get("status") in AUTH_STATUSES:
                raise ValueError(f"Refusing to overwrite authoritative applicability {rec['id']} with hypothesis")
            self.lib.register_hypothesis(rec)
            self.by_hyp_app.setdefault(meta.target_concept, set()).add(rec["id"])
        self.app_meta[meta.app_id] = meta

    def set_dormant(self, cid: str) -> None:
        if cid in self.pool_state and self.pool_state[cid] == "active":
            self.pool_state[cid] = "dormant"

    def wake(self, cid: str) -> None:
        if cid in self.lib.records and self.lib.records[cid].get("status") in AUTH_STATUSES:
            self.pool_state[cid] = "active"

    def revise(self, key: str, new_record: dict[str, Any]) -> dict[str, Any]:
        """Delegate revision to `ExecLibrary.revise`, enforce app contract, re-index & invalidate transitively."""
        if key in self.app_meta:
            _validate_app_rec_contract(new_record, require_complete=True)
        out = self.lib.revise(key, new_record)
        rt, ot = self.by_concept_tags.get(key, ("generic", "*"))
        self._index_add(key, self.lib.records[key], rt, ot)
        if key in self.app_meta:
            tgt = self.app_meta[key].target_concept
            self.by_verified_app.setdefault(tgt, set()).add(key)
        for dep in out["invalidated"]:
            self.pool_state[dep] = "invalidated"
            if dep in self.app_meta:
                tgt = self.app_meta[dep].target_concept
                if tgt in self.by_verified_app:
                    self.by_verified_app[tgt].discard(dep)
        self.by_dependency.clear()
        for cid, rec in self.lib.records.items():
            for d in rec.get("dependencies", ()):
                self.by_dependency.setdefault(d, set()).add(cid)
        return out

    def query_exact_scope(
        self,
        signature: tuple[Any, ...] | None = None,
        *,
        rel_tag: str | None = None,
        objective_tag: str | None = None,
        include_dormant: bool = False,
    ) -> list[str]:
        """Exact-scope O(min-bucket) index lookup using set-backed secondary indexes."""
        sets: list[set[str]] = []
        if signature is not None:
            sets.append(self.by_signature.get(signature, set()))
        if rel_tag is not None:
            sets.append(self.by_rel_tag.get(rel_tag, set()))
        if objective_tag is not None and objective_tag != "*":
            sets.append(self.by_objective.get(objective_tag, set()) | self.by_objective.get("*", set()))
        if not sets:
            cands = set(self.lib.records.keys())
        else:
            sets.sort(key=len)
            cands = set(sets[0])
            for s in sets[1:]:
                cands &= s
                if not cands:
                    return []
        if include_dormant:
            return sorted(c for c in cands if self.pool_state.get(c) in ("active", "dormant"))
        return sorted(c for c in cands if self.pool_state.get(c) == "active")

    def classify_activation(
        self,
        cid: str,
        ctx_args: tuple[Any, ...] | None,
        *,
        objective_tag: str = "*",
        use_verified_exclusions: bool = True,
        use_utility_ranking: bool = True,
    ) -> tuple[str, list[str]]:
        """Classify candidate strictly honoring `C1`, `C2`, `C7`, `C8`, `C9` and `spec.md` §4!"""
        rec = self.lib.records.get(cid)
        if rec is None:
            return ("unresolved", ["missing_record"])
        if rec.get("status") not in AUTH_STATUSES:
            return ("excluded_verified", ["not_authoritative"])
        if ctx_args is None:
            return ("unresolved", ["missing_context"])

        reasons: list[str] = []
        has_unresolved = False
        app_ids = self.by_verified_app.get(cid, set())

        for aid in sorted(app_ids):
            meta = self.app_meta.get(aid)
            arec = self.lib.records.get(aid)
            if meta is None or arec is None or arec.get("status") not in AUTH_STATUSES:
                continue
            if meta.objective_tag != "*" and objective_tag != "*" and meta.objective_tag != objective_tag:
                continue
            ver = arec.get("verification", {})
            is_exclusion_eligible = (
                use_verified_exclusions
                and meta.relevance_kind in ("semantic_applicability", "objective_relevance")
                and meta.condition_role in ("necessary", "necessary_for_objective")
                and ver.get("scope_complete") is True
                and ver.get("method") not in _NON_EXCLUSION_METHODS
                and meta.applicability_provenance not in ("empirical_economic_preference", "observational_applicability_hypothesis")
            )
            try:
                val = self.lib.call(aid, *ctx_args)
            except (ValueError, TypeError):
                reasons.append(f"unresolved_scope:{aid}")
                has_unresolved = True
                continue
            if type(val) is not bool:
                reasons.append(f"non_bool:{aid}")
                has_unresolved = True
                continue
            if not val and is_exclusion_eligible:
                return ("excluded_verified", [f"violated:{aid}"])
            if not val:
                reasons.append(f"soft_false:{aid}")
                if meta.relevance_kind != "computational_utility":
                    has_unresolved = True
            else:
                reasons.append(f"sat:{aid}")

        # Index-backed check for unverified hypotheses (never exclude, always `unresolved`!)
        hyp_ids = self.by_hyp_app.get(cid, set())
        if hyp_ids:
            has_unresolved = True
            reasons.extend(f"hyp:{h}" for h in sorted(hyp_ids))

        if has_unresolved:
            return ("unresolved", reasons)
        if self.pool_state.get(cid) == "dormant":
            return ("deferred", [*reasons, "dormant"])
        if use_utility_ranking and self.utility_score.get(cid, 0.0) < 0.0:
            return ("deferred", [*reasons, "low_empirical_utility"])
        return ("activated_now", reasons)

    def activate_candidates(
        self,
        candidates: list[str],
        ctx_args: tuple[Any, ...] | None,
        *,
        objective_tag: str = "*",
        use_verified_exclusions: bool = True,
        use_utility_ranking: bool = True,
    ) -> dict[str, list[str]]:
        buckets: dict[str, list[str]] = {st: [] for st in ACTIVATION_STATES}
        for cid in candidates:
            st, _ = self.classify_activation(
                cid, ctx_args,
                objective_tag=objective_tag,
                use_verified_exclusions=use_verified_exclusions,
                use_utility_ranking=use_utility_ranking,
            )
            buckets[st].append(cid)
        if use_utility_ranking:
            for k in ("activated_now", "deferred", "unresolved"):
                buckets[k].sort(key=lambda c: (-self.utility_score.get(c, 0.0), c))
        return buckets

    def to_json_bundle(self) -> str:
        payload = {
            "records": list(self.lib.records.values()),
            "hypotheses": list(self.lib.hypotheses.values()),
            "app_meta": {
                k: {
                    "app_id": m.app_id,
                    "target_concept": m.target_concept,
                    "relevance_kind": m.relevance_kind,
                    "condition_role": m.condition_role,
                    "applicability_provenance": m.applicability_provenance,
                    "scope_desc": m.scope_desc,
                    "objective_tag": m.objective_tag,
                    "economic_observations": m.economic_observations,
                }
                for k, m in self.app_meta.items()
            },
            "pool_state": self.pool_state,
            "by_concept_tags": {k: list(v) for k, v in self.by_concept_tags.items()},
            "utility_score": self.utility_score,
        }
        return json.dumps(payload)

    @classmethod
    def from_json_bundle(cls, text: str, *, skip_reverify: bool = False) -> "IndexedExecStore":
        """Restore persisted store; validates ALL metadata (`C1`, `C9`) always, and evidence unless `skip_reverify=True`."""
        data = json.loads(text)
        st = cls()
        st.by_concept_tags = {k: (v[0], v[1]) for k, v in data.get("by_concept_tags", {}).items()}
        for k, m in data.get("app_meta", {}).items():
            meta = AppMetadata(**m)
            meta.validate()
            if meta.app_id != k:
                raise ValueError(f"AppMetadata id mismatch in bundle: {k} vs {meta.app_id}")
            st.app_meta[k] = meta

        # Validate metadata strictly on EVERY authoritative record even if `skip_reverify=True`!
        valid_recs = []
        inv_recs = []
        for r in data["records"]:
            if r.get("status") in AUTH_STATUSES:
                _validate_record_meta(r["id"], r, allow_constructed=True)
                if r["id"] in st.app_meta:
                    _validate_app_rec_contract(r, require_complete=True)
                    if st.app_meta[r["id"]].applicability_provenance == "observational_applicability_hypothesis":
                        raise ValueError(f"C1 violation in bundle: observational hypothesis {r['id']} cannot be authoritative")
                valid_recs.append(r)
            else:
                inv_recs.append(r)

        if skip_reverify:
            for r in valid_recs:
                st.lib.records[r["id"]] = r
                rt, ot = st.by_concept_tags.get(r["id"], (r.get("rel_tag", "generic"), r.get("objective_tag", "*")))
                st._index_add(r["id"], r, rt, ot)
        else:
            st.bulk_load_fast(valid_recs, st.by_concept_tags)
        for r in inv_recs:
            st.lib.records[r["id"]] = r
            rt, ot = st.by_concept_tags.get(r["id"], (r.get("rel_tag", "generic"), r.get("objective_tag", "*")))
            st._index_add(r["id"], r, rt, ot)
            st.pool_state[r["id"]] = "invalidated"
        st.lib._rebuild_dependents()
        for h in data.get("hypotheses", []):
            h_norm = dict(h)
            h_norm["status"] = "hypothesis_unverified"
            st.lib.hypotheses[h_norm["id"]] = h_norm
            if h_norm["id"] in st.app_meta:
                st.by_hyp_app.setdefault(st.app_meta[h_norm["id"]].target_concept, set()).add(h_norm["id"])
        for aid, meta in st.app_meta.items():
            r = st.lib.records.get(aid)
            if r is not None and r.get("status") in AUTH_STATUSES:
                st.by_verified_app.setdefault(meta.target_concept, set()).add(aid)
        for cid, ps in data.get("pool_state", {}).items():
            if ps == "dormant" and st.lib.records.get(cid, {}).get("status") in AUTH_STATUSES:
                st.pool_state[cid] = "dormant"
        st.utility_score = {k: float(v) for k, v in data.get("utility_score", {}).items()}
        return st
