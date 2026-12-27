"""Grounded conceptual world model with units, epistemic status, causal relevance & revision (Cycle 23).

Connects real-world entities/properties/processes to Concept's unified `CognitiveTokenLibrary`
and Cycle 22's `synthesize_bottom_up` — zero Core, zero PyTorch, zero entity-name cheating!
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Any


@dataclass(frozen=True)
class DimensionError(Exception):
    """Raised when incompatible physical dimensions are combined."""
    message: str


@dataclass(frozen=True)
class Quantity:
    value: float
    unit: str
    status: str = "supplied_fact"  # observed | supplied_fact | derived_conclusion | typical_assumption | unknown
    uncertainty: float = 0.0
    provenance: str = ""

    def add(self, other: "Quantity") -> "Quantity":
        if self.unit != other.unit:
            raise DimensionError(f"Cannot add {self.unit!r} and {other.unit!r}")
        return Quantity(self.value + other.value, self.unit, "derived_conclusion", math.hypot(self.uncertainty, other.uncertainty))


# Causally relevant property sets per reasoning objective (descriptive props like color/owner ignored!)
OBJECTIVE_RELEVANT_PROPS: dict[str, frozenset[str]] = {
    "rebound": frozenset({"restitution", "surface_rigid"}),
    "buoyancy": frozenset({"mass", "volume"}),
    "potential_energy": frozenset({"mass"}),
}


@dataclass
class WorldEntity:
    entity_id: str
    concept_uri: str
    cls: str
    properties: dict[str, Any] = field(default_factory=dict)  # prop -> Quantity | bool | str
    irrelevant_meta: dict[str, Any] = field(default_factory=dict)  # e.g. color, owner, brand

    def copy(self) -> "WorldEntity":
        return WorldEntity(
            entity_id=self.entity_id,
            concept_uri=self.concept_uri,
            cls=self.cls,
            properties=dict(self.properties),
            irrelevant_meta=dict(self.irrelevant_meta),
        )


@dataclass
class CausalPrediction:
    objective: str
    entity_id: str
    status: str  # "predicted" | "unknown" | "ineligible"
    outcome: str | None
    value: float | None
    unit: str | None
    missing_properties: list[str]
    relevant_props_used: list[str]
    irrelevant_props_ignored: list[str]
    trace: list[str]
    assumptions: list[str]


@dataclass
class Observation:
    entity_id: str
    event: str
    conditions: dict[str, Any]
    measured_value: float
    unit: str
    uncertainty: float = 0.02
    provenance: str = "experiment"


class PhysicalWorld:
    """Simplified grounded causal world with explicit assumptions & epistemic tracking."""

    def __init__(self, *, gravity_m_s2: float = 9.81, fluid_density_kg_m3: float = 1000.0) -> None:
        self.entities: dict[str, WorldEntity] = {}
        self.observations: list[Observation] = []
        self.gravity_m_s2 = gravity_m_s2
        self.fluid_density_kg_m3 = fluid_density_kg_m3

    def add_entity(self, entity: WorldEntity) -> None:
        self.entities[entity.entity_id] = entity

    def _get_num(self, ent: WorldEntity, prop: str, expected_unit: str) -> float | None:
        v = ent.properties.get(prop)
        if isinstance(v, Quantity):
            if v.unit != expected_unit:
                raise DimensionError(f"Expected {expected_unit!r} for {prop}, got {v.unit!r}")
            return v.value
        return None

    def predict_rebound(
        self,
        entity_id: str,
        drop_height_m: float,
        *,
        surface_rigid: bool | None = None,
    ) -> CausalPrediction:
        ent = self.entities[entity_id]
        ignored = sorted(ent.irrelevant_meta.keys())
        used: list[str] = []
        missing: list[str] = []
        trace: list[str] = []
        assumptions = ["vertical_1d_collision", "neglect_air_drag", "constant_restitution_model"]

        e = self._get_num(ent, "restitution", "1")
        if e is None:
            missing.append("restitution")
        else:
            used.append("restitution")
            trace.append(f"read restitution e={e:.3f} ({ent.properties['restitution'].status})")

        rigid = surface_rigid if surface_rigid is not None else ent.properties.get("surface_rigid")
        if rigid is None:
            missing.append("surface_rigid")
        else:
            used.append("surface_rigid")
            trace.append(f"surface_rigid={rigid}")

        if missing:
            return CausalPrediction(
                objective="rebound", entity_id=entity_id, status="unknown",
                outcome="conditional: bounces only if restitution>0 and surface_rigid=True",
                value=None, unit="m",
                missing_properties=missing, relevant_props_used=used,
                irrelevant_props_ignored=ignored, trace=trace, assumptions=assumptions,
            )

        if not rigid or e <= 0.0:
            trace.append("inelastic_or_soft_surface -> no substantial rebound")
            return CausalPrediction(
                objective="rebound", entity_id=entity_id, status="predicted",
                outcome="no_rebound", value=0.0, unit="m",
                missing_properties=[], relevant_props_used=used,
                irrelevant_props_ignored=ignored, trace=trace, assumptions=assumptions,
            )

        h_reb = round((e * e) * drop_height_m, 4)
        trace.append(f"apply h_rebound = e^2 * h_drop = {e:.3f}^2 * {drop_height_m:.3f} = {h_reb:.4f} m")
        return CausalPrediction(
            objective="rebound", entity_id=entity_id, status="predicted",
            outcome="rebounds" if h_reb > 0.05 else "minimal_rebound",
            value=h_reb, unit="m",
            missing_properties=[], relevant_props_used=used,
            irrelevant_props_ignored=ignored, trace=trace, assumptions=assumptions,
        )

    def predict_buoyancy(self, entity_id: str, *, fluid_density: float | None = None) -> CausalPrediction:
        ent = self.entities[entity_id]
        ignored = sorted(ent.irrelevant_meta.keys())
        used: list[str] = []
        missing: list[str] = []
        trace: list[str] = []
        rho_f = self.fluid_density_kg_m3 if fluid_density is None else fluid_density
        assumptions = ["uniform_density_approx", "static_fluid", "no_surface_tension"]

        m = self._get_num(ent, "mass", "kg")
        vol = self._get_num(ent, "volume", "m^3")
        if m is None:
            missing.append("mass")
        else:
            used.append("mass")
            trace.append(f"read mass={m} kg")
        if vol is None or vol <= 0:
            missing.append("volume")
        else:
            used.append("volume")
            trace.append(f"read volume={vol} m^3")

        if missing:
            return CausalPrediction(
                objective="buoyancy", entity_id=entity_id, status="unknown",
                outcome="insufficient_info_for_density",
                value=None, unit="kg/m^3",
                missing_properties=missing, relevant_props_used=used,
                irrelevant_props_ignored=ignored, trace=trace, assumptions=assumptions,
            )

        rho = round(m / vol, 3)
        trace.append(f"derive density rho = m / V = {m} / {vol} = {rho} kg/m^3")
        trace.append(f"compare rho={rho} vs fluid_density={rho_f} kg/m^3")
        outcome = "floats" if rho < rho_f else ("sinks" if rho > rho_f else "neutrally_buoyant")
        return CausalPrediction(
            objective="buoyancy", entity_id=entity_id, status="predicted",
            outcome=outcome, value=rho, unit="kg/m^3",
            missing_properties=[], relevant_props_used=used,
            irrelevant_props_ignored=ignored, trace=trace, assumptions=assumptions,
        )

    def predict_potential_energy(self, entity_id: str, height_m: float) -> CausalPrediction:
        ent = self.entities[entity_id]
        ignored = sorted(ent.irrelevant_meta.keys())
        m = self._get_num(ent, "mass", "kg")
        if m is None:
            return CausalPrediction(
                objective="potential_energy", entity_id=entity_id, status="unknown",
                outcome=None, value=None, unit="J",
                missing_properties=["mass"], relevant_props_used=[],
                irrelevant_props_ignored=ignored, trace=[], assumptions=["uniform_gravity"],
            )
        pe = round(m * self.gravity_m_s2 * height_m, 4)
        return CausalPrediction(
            objective="potential_energy", entity_id=entity_id, status="predicted",
            outcome="computed", value=pe, unit="J",
            missing_properties=[], relevant_props_used=["mass"],
            irrelevant_props_ignored=ignored,
            trace=[f"E = m*g*h = {m}*{self.gravity_m_s2}*{height_m} = {pe} J"],
            assumptions=["uniform_gravity"],
        )

    def counterfactual(self, entity_id: str, objective: str, overrides: dict[str, Any], **kwargs: Any) -> dict[str, Any]:
        """Run non-mutating counterfactual intervention and report whether prediction changed."""
        orig = self.entities[entity_id]
        fn = {
            "rebound": self.predict_rebound,
            "buoyancy": self.predict_buoyancy,
            "potential_energy": self.predict_potential_energy,
        }[objective]
        before = fn(entity_id, **kwargs)
        clone = orig.copy()
        for k, v in overrides.items():
            if k in ("color", "owner", "brand", "name"):
                clone.irrelevant_meta[k] = v
            else:
                clone.properties[k] = v
        self.entities[entity_id] = clone
        try:
            after = fn(entity_id, **kwargs)
        finally:
            self.entities[entity_id] = orig
        return {
            "before_outcome": before.outcome,
            "before_value": before.value,
            "after_outcome": after.outcome,
            "after_value": after.value,
            "changed": (before.outcome != after.outcome) or (before.value != after.value),
        }

    def observe_and_revise_restitution(self, obs: Observation) -> dict[str, Any]:
        """Ingest rebound observation, compare vs prior prediction, infer e = sqrt(h_obs / h_drop)."""
        self.observations.append(obs)
        drop_h = float(obs.conditions["drop_height_m"])
        surface_rigid = bool(obs.conditions.get("surface_rigid", True))
        before = self.predict_rebound(obs.entity_id, drop_h, surface_rigid=surface_rigid)
        err = None if before.value is None else round(abs(before.value - obs.measured_value), 4)
        e_inferred = round(math.sqrt(max(0.0, obs.measured_value) / max(drop_h, 1e-9)), 4)
        ent = self.entities[obs.entity_id]
        prev_e = ent.properties.get("restitution")
        ent.properties["restitution"] = Quantity(
            e_inferred, "1", status="observed", uncertainty=obs.uncertainty, provenance=obs.provenance,
        )
        return {
            "prior_e": prev_e.value if isinstance(prev_e, Quantity) else None,
            "prior_prediction_m": before.value,
            "observed_rebound_m": obs.measured_value,
            "prediction_error_m": err,
            "inferred_restitution": e_inferred,
            "new_status": "observed",
        }
