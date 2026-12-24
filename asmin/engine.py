"""ASMIN agricultural scenario engines.

The aggregate mode preserves the original ASMIN 1.x calculation. The optional
stage mode adds ordered soil-water storage and stage-specific ET/yield response.
All calculated yields remain scenario indicators, not calibrated predictions.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields, replace
import math
from typing import Any


@dataclass(frozen=True, slots=True)
class CropStage:
    """One ordered crop-development stage; water values are period totals in mm."""
    name: str
    days: int
    et0_mm: float
    crop_coefficient: float
    rainfall_mm: float
    rainfall_effectiveness_fraction: float
    irrigation_mm: float
    irrigation_efficiency_fraction: float
    ky: float

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("stage name must be a non-empty string")
        if isinstance(self.days, bool) or not isinstance(self.days, int) or self.days < 1:
            raise ValueError("stage days must be a positive integer")
        for item in fields(self):
            if item.name in {"name", "days"}:
                continue
            value = getattr(self, item.name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"stage {item.name} must be a number")
            if not math.isfinite(float(value)):
                raise ValueError(f"stage {item.name} must be finite")
            if value < 0:
                raise ValueError(f"stage {item.name} must be zero or greater")
        for name in ("et0_mm", "crop_coefficient"):
            if getattr(self, name) <= 0:
                raise ValueError(f"stage {name} must be greater than zero")
        for name in ("rainfall_effectiveness_fraction", "irrigation_efficiency_fraction"):
            if not 0 <= getattr(self, name) <= 1:
                raise ValueError(f"stage {name} must be between 0 and 1")
        if self.ky > 3:
            raise ValueError("stage ky must be between 0 and 3")

    @classmethod
    def from_mapping(cls, values: Any) -> "CropStage":
        if not isinstance(values, dict):
            raise ValueError("each crop stage must be a JSON object")
        expected = {item.name for item in fields(cls)}
        missing = sorted(expected - set(values))
        unknown = sorted(set(values) - expected)
        if missing:
            raise ValueError("missing crop-stage fields: " + ", ".join(missing))
        if unknown:
            raise ValueError("unknown crop-stage fields: " + ", ".join(unknown))
        try:
            return cls(**values)
        except TypeError as exc:
            raise ValueError(f"invalid crop-stage fields: {exc}") from exc

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class FieldScenario:
    """Seasonal inputs. Water depths are mm and nitrogen is kg N/ha."""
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
    crop_stages: tuple[CropStage, ...] | None = None

    def __post_init__(self) -> None:
        for name in ("field_name", "crop_name"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        for item in fields(self):
            if item.name in {"field_name", "crop_name", "crop_stages"}:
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
        if self.crop_stages is not None:
            if not isinstance(self.crop_stages, tuple) or not self.crop_stages:
                raise ValueError("crop_stages must be a non-empty tuple when supplied")
            if len(self.crop_stages) > 8:
                raise ValueError("crop_stages may contain at most 8 stages")
            if any(not isinstance(stage, CropStage) for stage in self.crop_stages):
                raise ValueError("crop_stages must contain CropStage values")
            names = [stage.name.strip().casefold() for stage in self.crop_stages]
            if len(names) != len(set(names)):
                raise ValueError("crop-stage names must be unique")
            if sum(stage.days for stage in self.crop_stages) > 366:
                raise ValueError("total crop-stage duration cannot exceed 366 days")

    @classmethod
    def from_mapping(cls, values: Any) -> "FieldScenario":
        if not isinstance(values, dict):
            raise ValueError("scenario input must be a JSON object")
        expected = {item.name for item in fields(cls)}
        required = expected - {"crop_stages"}
        missing = sorted(required - set(values))
        unknown = sorted(set(values) - expected)
        if missing:
            raise ValueError("missing required fields: " + ", ".join(missing))
        if unknown:
            raise ValueError("unknown fields: " + ", ".join(unknown))
        supplied = dict(values)
        if "crop_stages" in supplied and supplied["crop_stages"] is not None:
            raw_stages = supplied["crop_stages"]
            if not isinstance(raw_stages, list) or not raw_stages:
                raise ValueError("crop_stages must be a non-empty JSON array")
            if len(raw_stages) > 8:
                raise ValueError("crop_stages may contain at most 8 stages")
            supplied["crop_stages"] = tuple(CropStage.from_mapping(stage) for stage in raw_stages)
        try:
            return cls(**supplied)
        except TypeError as exc:
            raise ValueError(f"invalid scenario fields: {exc}") from exc

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        if self.crop_stages is not None:
            result["crop_stages"] = [stage.to_dict() for stage in self.crop_stages]
        return result


def _nitrogen_result(scenario: FieldScenario) -> tuple[float, float, float]:
    available = scenario.soil_available_n_kg_ha + (
        scenario.fertilizer_n_kg_ha * scenario.fertilizer_n_recovery_fraction
    )
    ratio = min(1.0, available / scenario.crop_n_requirement_kg_ha)
    surplus = max(0.0, available - scenario.crop_n_requirement_kg_ha)
    return available, ratio, surplus


def _simulate_aggregate(scenario: FieldScenario) -> dict[str, Any]:
    demand = scenario.seasonal_et0_mm * scenario.crop_coefficient
    effective_rain = scenario.seasonal_rainfall_mm * scenario.rainfall_effectiveness_fraction
    effective_irrigation = scenario.applied_irrigation_mm * scenario.irrigation_efficiency_fraction
    soil_water = min(scenario.initial_available_soil_water_mm, scenario.soil_water_capacity_mm)
    supply = effective_rain + effective_irrigation + soil_water
    actual_water = min(demand, supply)
    water_ratio = min(1.0, actual_water / demand)
    return {
        "demand": demand, "effective_rain": effective_rain,
        "effective_irrigation": effective_irrigation, "soil_water": soil_water,
        "supply": supply, "actual_water": actual_water,
        "deficit": max(0.0, demand - actual_water),
        "surplus": max(0.0, supply - demand),
        "water_ratio": water_ratio,
        "water_yield_factor": water_ratio ** 0.75,
        "stage_results": [],
        "final_soil_water": min(scenario.soil_water_capacity_mm, max(0.0, supply - actual_water)),
        "overflow": 0.0,
        "mode": "seasonal-aggregate",
    }


def _simulate_staged(scenario: FieldScenario) -> dict[str, Any]:
    """Run a sequential root-zone bucket with uniform within-stage daily inputs."""
    storage = scenario.initial_available_soil_water_mm
    initial_storage = storage
    demand_total = rain_total = irrigation_total = actual_total = deficit_total = overflow_total = 0.0
    stage_results: list[dict[str, Any]] = []
    water_yield_factor = 1.0

    for stage in scenario.crop_stages or ():
        demand = stage.et0_mm * stage.crop_coefficient
        effective_rain = stage.rainfall_mm * stage.rainfall_effectiveness_fraction
        effective_irrigation = stage.irrigation_mm * stage.irrigation_efficiency_fraction
        daily_demand = demand / stage.days
        daily_rain = effective_rain / stage.days
        daily_irrigation = effective_irrigation / stage.days
        stage_start_storage = storage
        stage_actual = stage_overflow = 0.0

        # Stage totals are spread evenly over the entered number of days.
        # This is a simple daily bucket, not a weather-event or hydraulic model.
        for _day in range(stage.days):
            unbounded_available = storage + daily_rain + daily_irrigation
            overflow = max(0.0, unbounded_available - scenario.soil_water_capacity_mm)
            accessible_water = min(scenario.soil_water_capacity_mm, unbounded_available)
            actual_day = min(daily_demand, accessible_water)
            storage = max(0.0, accessible_water - actual_day)
            stage_actual += actual_day
            stage_overflow += overflow

        relative_et = min(1.0, stage_actual / demand)
        stage_yield_factor = max(0.0, 1.0 - stage.ky * (1.0 - relative_et))
        water_yield_factor *= stage_yield_factor
        deficit = max(0.0, demand - stage_actual)

        stage_results.append({
            "stage": stage.name,
            "days": stage.days,
            "potential_crop_et_mm": demand,
            "effective_rainfall_mm": effective_rain,
            "effective_irrigation_mm": effective_irrigation,
            "soil_water_start_mm": stage_start_storage,
            "actual_crop_et_mm": stage_actual,
            "soil_water_end_mm": storage,
            "unretained_water_mm": stage_overflow,
            "relative_et": relative_et,
            "ky": stage.ky,
            "stage_yield_response_factor": stage_yield_factor,
            "water_deficit_mm": deficit,
        })
        demand_total += demand
        rain_total += effective_rain
        irrigation_total += effective_irrigation
        actual_total += stage_actual
        deficit_total += deficit
        overflow_total += stage_overflow

    ratio = min(1.0, actual_total / demand_total) if demand_total > 0 else 0.0
    return {
        "demand": demand_total,
        "effective_rain": rain_total,
        "effective_irrigation": irrigation_total,
        "soil_water": initial_storage,
        "supply": initial_storage + rain_total + irrigation_total,
        "actual_water": actual_total,
        "deficit": deficit_total,
        "surplus": overflow_total,
        "water_ratio": ratio,
        "water_yield_factor": min(1.0, max(0.0, water_yield_factor)),
        "stage_results": stage_results,
        "final_soil_water": storage,
        "overflow": overflow_total,
        "mode": "stage-resolved-daily-bucket",
    }

def simulate(scenario: FieldScenario) -> dict[str, Any]:
    """Run aggregate mode or ordered stage-water-bucket mode."""
    if not isinstance(scenario, FieldScenario):
        raise TypeError("scenario must be a FieldScenario")
    water = _simulate_staged(scenario) if scenario.crop_stages else _simulate_aggregate(scenario)
    available_n, nitrogen_ratio, nitrogen_surplus = _nitrogen_result(scenario)
    nitrogen_yield_factor = nitrogen_ratio ** 0.25
    water_yield_factor = water["water_yield_factor"]
    yield_index = min(1.0, max(0.0, water_yield_factor * nitrogen_yield_factor))
    estimated_yield = scenario.yield_potential_t_ha * yield_index
    production = estimated_yield * scenario.area_ha
    gross_irrigation = (
        sum(stage.irrigation_mm for stage in scenario.crop_stages)
        if scenario.crop_stages else scenario.applied_irrigation_mm
    )
    irrigation_volume = gross_irrigation * scenario.area_ha * 10.0
    crop_water_volume = water["actual_water"] * scenario.area_ha * 10.0
    water_productivity = production * 1000.0 / crop_water_volume if crop_water_volume > 0 else 0.0
    metrics = {
        "crop_water_demand_mm": water["demand"],
        "effective_rainfall_mm": water["effective_rain"],
        "effective_irrigation_mm": water["effective_irrigation"],
        "initial_soil_water_mm": water["soil_water"],
        "total_water_supply_mm": water["supply"],
        "actual_crop_water_use_mm": water["actual_water"],
        "water_deficit_mm": water["deficit"],
        "water_surplus_mm": water["surplus"],
        "water_sufficiency_pct": water["water_ratio"] * 100.0,
        "available_nitrogen_kg_ha": available_n,
        "nitrogen_sufficiency_pct": nitrogen_ratio * 100.0,
        "nitrogen_surplus_kg_ha": nitrogen_surplus,
        "water_yield_response_factor_pct": water_yield_factor * 100.0,
        "nitrogen_yield_response_factor_pct": nitrogen_yield_factor * 100.0,
        "yield_index_pct": yield_index * 100.0,
        "estimated_yield_t_ha": estimated_yield,
        "estimated_production_t": production,
        "irrigation_volume_m3": irrigation_volume,
        "crop_water_use_m3": crop_water_volume,
        "water_productivity_kg_m3": water_productivity,
        "final_available_soil_water_mm": water["final_soil_water"],
        "unretained_water_mm": water["overflow"],
        "mode": water["mode"],
    }

    warnings: list[str] = []
    if water["water_ratio"] < 0.999:
        warnings.append("Modeled actual crop ET is below potential crop ET.")
    if nitrogen_ratio < 0.999:
        warnings.append("Modeled available nitrogen is below the stated crop requirement.")
    if water["overflow"] > 0:
        warnings.append("Some stage water input exceeds the modeled soil-water storage capacity.")
    if scenario.crop_stages:
        warnings.append("Stage response uses user-supplied Ky values and a multiplicative stage approximation.")
    else:
        warnings.append("Aggregate mode uses a simplified seasonal water response.")
    warnings.append("Yield is an indicative scenario estimate, not a calibrated field forecast.")

    return {
        "model": {
            "name": "ASMIN agricultural scenario engine",
            "version": "2.0.0",
            "mode": water["mode"],
            "water_yield_method": (
                "product of stage factors: max(0, 1 - Ky × (1 - ETa/ETm))"
                if scenario.crop_stages else
                "aggregate water sufficiency raised to 0.75"
            ),
            "nitrogen_yield_method": "nitrogen sufficiency raised to 0.25",
        },
        "scenario": scenario.to_dict(),
        "metrics": metrics,
        "stage_results": water["stage_results"],
        "warnings": warnings,
    }


def compare_scenarios(items: Any) -> dict[str, Any]:
    """Compare 2–12 named scenarios against the first item as the baseline."""
    if not isinstance(items, list) or not 2 <= len(items) <= 12:
        raise ValueError("scenarios must be an array containing 2 to 12 entries")
    names: list[str] = []
    reports: list[tuple[str, dict[str, Any]]] = []
    for item in items:
        if not isinstance(item, dict) or set(item) != {"name", "scenario"}:
            raise ValueError("each comparison entry must contain only name and scenario")
        name = item["name"]
        if not isinstance(name, str) or not name.strip():
            raise ValueError("comparison scenario name must be non-empty")
        name = name.strip()
        if name.casefold() in {existing.casefold() for existing in names}:
            raise ValueError("comparison scenario names must be unique")
        names.append(name)
        scenario = item["scenario"]
        if not isinstance(scenario, FieldScenario):
            scenario = FieldScenario.from_mapping(scenario)
        reports.append((name, simulate(scenario)))

    baseline = reports[0][1]["metrics"]
    rankings = sorted(
        range(len(reports)),
        key=lambda index: reports[index][1]["metrics"]["estimated_yield_t_ha"],
        reverse=True,
    )
    rank_by_index = {index: rank + 1 for rank, index in enumerate(rankings)}
    results = []
    for index, (name, report) in enumerate(reports):
        metric = report["metrics"]
        base_yield = baseline["estimated_yield_t_ha"]
        delta_yield = metric["estimated_yield_t_ha"] - base_yield
        results.append({
            "name": name,
            "rank": rank_by_index[index],
            "estimated_yield_t_ha": metric["estimated_yield_t_ha"],
            "estimated_production_t": metric["estimated_production_t"],
            "water_sufficiency_pct": metric["water_sufficiency_pct"],
            "nitrogen_sufficiency_pct": metric["nitrogen_sufficiency_pct"],
            "water_deficit_mm": metric["water_deficit_mm"],
            "yield_delta_t_ha": delta_yield,
            "yield_delta_pct": (delta_yield / base_yield * 100.0) if base_yield > 0 else None,
        })
    return {
        "baseline_name": names[0],
        "ranked_names": [names[index] for index in rankings],
        "results": results,
        "warnings": [
            "Ranking is based on the supplied scenario assumptions, not a field-validated forecast.",
            "The first submitted scenario is the comparison baseline.",
        ],
    }


def _scale_scenario_parameter(
    scenario: FieldScenario, parameter: str, multiplier: float
) -> FieldScenario:
    if scenario.crop_stages:
        stage_attribute = {
            "seasonal_et0_mm": "et0_mm",
            "seasonal_rainfall_mm": "rainfall_mm",
            "applied_irrigation_mm": "irrigation_mm",
        }.get(parameter)
        if stage_attribute:
            stages = tuple(
                replace(stage, **{stage_attribute: getattr(stage, stage_attribute) * multiplier})
                for stage in scenario.crop_stages
            )
            updated_value = sum(getattr(stage, stage_attribute) for stage in stages)
            return replace(scenario, **{parameter: updated_value, "crop_stages": stages})
        return replace(scenario, **{parameter: getattr(scenario, parameter) * multiplier})
    return replace(scenario, **{parameter: getattr(scenario, parameter) * multiplier})


def sensitivity_analysis(
    scenario: FieldScenario, perturbation_fraction: float = 0.10
) -> dict[str, Any]:
    """Run deterministic one-at-a-time low/high perturbations around a scenario."""
    if not isinstance(scenario, FieldScenario):
        raise TypeError("scenario must be a FieldScenario")
    if isinstance(perturbation_fraction, bool) or not isinstance(perturbation_fraction, (int, float)):
        raise ValueError("perturbation_fraction must be a number")
    if not math.isfinite(float(perturbation_fraction)) or not 0.01 <= perturbation_fraction <= 0.50:
        raise ValueError("perturbation_fraction must be between 0.01 and 0.50")

    parameters = (
        "seasonal_et0_mm", "seasonal_rainfall_mm", "applied_irrigation_mm",
        "soil_available_n_kg_ha", "fertilizer_n_kg_ha", "yield_potential_t_ha",
    )
    baseline = simulate(scenario)["metrics"]["estimated_yield_t_ha"]
    results = []
    for parameter in parameters:
        stage_attribute = {
            "seasonal_et0_mm": "et0_mm",
            "seasonal_rainfall_mm": "rainfall_mm",
            "applied_irrigation_mm": "irrigation_mm",
        }.get(parameter)
        centre = (
            sum(getattr(stage, stage_attribute) for stage in scenario.crop_stages)
            if scenario.crop_stages and stage_attribute
            else getattr(scenario, parameter)
        )
        low_scenario = _scale_scenario_parameter(scenario, parameter, 1.0 - perturbation_fraction)
        high_scenario = _scale_scenario_parameter(scenario, parameter, 1.0 + perturbation_fraction)
        low_yield = simulate(low_scenario)["metrics"]["estimated_yield_t_ha"]
        high_yield = simulate(high_scenario)["metrics"]["estimated_yield_t_ha"]
        low_delta = low_yield - baseline
        high_delta = high_yield - baseline
        results.append({
            "parameter": parameter,
            "baseline_value": centre,
            "low_value": centre * (1.0 - perturbation_fraction),
            "high_value": centre * (1.0 + perturbation_fraction),
            "low_yield_t_ha": low_yield,
            "high_yield_t_ha": high_yield,
            "low_delta_t_ha": low_delta,
            "high_delta_t_ha": high_delta,
            "max_absolute_delta_t_ha": max(abs(low_delta), abs(high_delta)),
            "low_delta_pct": (low_delta / baseline * 100.0) if baseline > 0 else None,
            "high_delta_pct": (high_delta / baseline * 100.0) if baseline > 0 else None,
        })
    results.sort(key=lambda item: item["max_absolute_delta_t_ha"], reverse=True)
    return {
        "baseline_yield_t_ha": baseline,
        "perturbation_fraction": float(perturbation_fraction),
        "method": "deterministic one-at-a-time sensitivity",
        "results": results,
        "warnings": [
            "Sensitivity ranges are arithmetic perturbations, not probability intervals or confidence bounds.",
            "Parameter changes are applied independently; interactions are not estimated.",
        ],
    }
