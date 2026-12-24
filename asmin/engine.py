"""Transparent seasonal field model; this is not a calibrated crop forecast."""
from __future__ import annotations
from dataclasses import asdict, dataclass, fields
import math
from typing import Any


@dataclass(frozen=True, slots=True)
class FieldScenario:
    """Water depths use mm; nitrogen values use kg N/ha."""
    field_name: str
    crop_name: str
    area_ha: float
    yield_potential_t_ha: float
    seasonal_et0_mm: float
    crop_coefficient: float
    seasonal_rainfall_mm: float
    rainfall_effectiveness_fraction: float
    applied_irrigation_mm: float
    irrigation_efficiency_fraction: float
    initial_available_soil_water_mm: float
    soil_water_capacity_mm: float
    soil_available_n_kg_ha: float
    fertilizer_n_kg_ha: float
    fertilizer_n_recovery_fraction: float
    crop_n_requirement_kg_ha: float

    def __post_init__(self) -> None:
        for name in ("field_name", "crop_name"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        for item in fields(self):
            if item.name in {"field_name", "crop_name"}:
                continue
            value = getattr(self, item.name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{item.name} must be a number")
            if not math.isfinite(float(value)):
                raise ValueError(f"{item.name} must be finite")
            if value < 0:
                raise ValueError(f"{item.name} must be zero or greater")
        for name in ("area_ha", "yield_potential_t_ha", "seasonal_et0_mm",
                     "crop_coefficient", "soil_water_capacity_mm", "crop_n_requirement_kg_ha"):
            if getattr(self, name) <= 0:
                raise ValueError(f"{name} must be greater than zero")
        for name in ("rainfall_effectiveness_fraction", "irrigation_efficiency_fraction",
                     "fertilizer_n_recovery_fraction"):
            if not 0 <= getattr(self, name) <= 1:
                raise ValueError(f"{name} must be between 0 and 1")
        if self.initial_available_soil_water_mm > self.soil_water_capacity_mm:
            raise ValueError("initial_available_soil_water_mm cannot exceed soil_water_capacity_mm")

    @classmethod
    def from_mapping(cls, values: Any) -> "FieldScenario":
        if not isinstance(values, dict):
            raise ValueError("scenario input must be a JSON object")
        expected = {item.name for item in fields(cls)}
        missing, unknown = sorted(expected - set(values)), sorted(set(values) - expected)
        if missing:
            raise ValueError("missing required fields: " + ", ".join(missing))
        if unknown:
            raise ValueError("unknown fields: " + ", ".join(unknown))
        try:
            return cls(**values)
        except TypeError as exc:
            raise ValueError(f"invalid scenario fields: {exc}") from exc

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def simulate(scenario: FieldScenario) -> dict[str, Any]:
    """Estimate seasonal resource sufficiency and yield using a stated heuristic.

    Yield index = water_sufficiency^0.75 * nitrogen_sufficiency^0.25.
    Daily weather, crop phenology, soil texture, losses, pests, economics, and
    uncertainty distributions are not modeled.
    """
    if not isinstance(scenario, FieldScenario):
        raise TypeError("scenario must be a FieldScenario")
    demand = scenario.seasonal_et0_mm * scenario.crop_coefficient
    effective_rain = scenario.seasonal_rainfall_mm * scenario.rainfall_effectiveness_fraction
    effective_irrigation = scenario.applied_irrigation_mm * scenario.irrigation_efficiency_fraction
    soil_water = min(scenario.initial_available_soil_water_mm, scenario.soil_water_capacity_mm)
    supply = effective_rain + effective_irrigation + soil_water
    actual_water = min(demand, supply)
    water_ratio = min(1.0, actual_water / demand)
    water_deficit = max(0.0, demand - actual_water)
    water_surplus = max(0.0, supply - demand)
    available_n = scenario.soil_available_n_kg_ha + (
        scenario.fertilizer_n_kg_ha * scenario.fertilizer_n_recovery_fraction
    )
    nitrogen_ratio = min(1.0, available_n / scenario.crop_n_requirement_kg_ha)
    yield_index = water_ratio ** 0.75 * nitrogen_ratio ** 0.25
    yield_t_ha = scenario.yield_potential_t_ha * yield_index
    production_t = yield_t_ha * scenario.area_ha
    irrigation_m3 = scenario.applied_irrigation_mm * scenario.area_ha * 10.0
    effective_irrigation_m3 = effective_irrigation * scenario.area_ha * 10.0
    crop_water_m3 = actual_water * scenario.area_ha * 10.0
    productivity = production_t * 1000.0 / crop_water_m3 if crop_water_m3 > 0 else 0.0
    metrics = {
        "crop_water_demand_mm": demand, "effective_rainfall_mm": effective_rain,
        "effective_irrigation_mm": effective_irrigation, "initial_soil_water_mm": soil_water,
        "total_water_supply_mm": supply, "actual_crop_water_use_mm": actual_water,
        "water_deficit_mm": water_deficit, "water_surplus_mm": water_surplus,
        "water_sufficiency_pct": water_ratio * 100.0, "available_nitrogen_kg_ha": available_n,
        "nitrogen_sufficiency_pct": nitrogen_ratio * 100.0,
        "nitrogen_surplus_kg_ha": max(0.0, available_n - scenario.crop_n_requirement_kg_ha),
        "yield_index_pct": yield_index * 100.0, "estimated_yield_t_ha": yield_t_ha,
        "estimated_production_t": production_t, "irrigation_volume_m3": irrigation_m3,
        "effective_irrigation_volume_m3": effective_irrigation_m3,
        "crop_water_use_m3": crop_water_m3, "water_productivity_kg_m3": productivity,
    }
    warnings = []
    if water_ratio < 0.999:
        warnings.append("The modeled seasonal water supply is below estimated crop demand.")
    if nitrogen_ratio < 0.999:
        warnings.append("The modeled available nitrogen is below the stated crop requirement.")
    if water_surplus > 0:
        warnings.append("Water supply exceeds modeled demand; storage, runoff, and drainage are not modeled.")
    warnings.append("Yield is an indicative scenario estimate, not a calibrated field forecast.")
    return {
        "model": {"name": "ASMIN seasonal field scenario model", "version": "1.0.0",
                  "yield_response": "water_sufficiency^0.75 * nitrogen_sufficiency^0.25"},
        "scenario": scenario.to_dict(), "metrics": metrics, "warnings": warnings,
    }
