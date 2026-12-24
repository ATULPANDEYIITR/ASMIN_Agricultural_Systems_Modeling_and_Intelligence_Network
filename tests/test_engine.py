import json
from dataclasses import replace
from pathlib import Path
import unittest

from asmin.engine import (
    CropStage,
    FieldScenario,
    compare_scenarios,
    sensitivity_analysis,
    simulate,
)

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "data" / "example_scenario.json"


def scenario():
    return FieldScenario.from_mapping(json.loads(EXAMPLE.read_text(encoding="utf-8")))


def staged_scenario():
    return replace(
        scenario(),
        initial_available_soil_water_mm=40,
        soil_water_capacity_mm=100,
        crop_stages=(
            CropStage("Establishment", 20, 100, 1.0, 0, 1.0, 0, 1.0, 1.0),
            CropStage("Flowering", 30, 100, 1.0, 100, 1.0, 0, 1.0, 1.5),
        ),
    )


class ScenarioValidationTests(unittest.TestCase):
    def test_example_scenario_loads(self):
        value = scenario()
        self.assertEqual(value.field_name, "North Farm")
        self.assertEqual(value.crop_name, "Maize")
        self.assertIsNone(value.crop_stages)

    def test_missing_and_unknown_keys_are_rejected(self):
        values = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        with self.assertRaisesRegex(ValueError, "unknown fields"):
            FieldScenario.from_mapping({**values, "rainfal_mm": 5})
        with self.assertRaisesRegex(ValueError, "missing required fields"):
            FieldScenario.from_mapping({"field_name": "North Farm"})

    def test_efficiency_fraction_must_be_bounded(self):
        with self.assertRaisesRegex(ValueError, "between 0 and 1"):
            replace(scenario(), irrigation_efficiency_fraction=1.2)

    def test_initial_soil_water_must_not_exceed_capacity(self):
        with self.assertRaisesRegex(ValueError, "cannot exceed"):
            replace(scenario(), initial_available_soil_water_mm=200)

    def test_non_finite_number_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "finite"):
            replace(scenario(), seasonal_rainfall_mm=float("nan"))

    def test_stage_mapping_is_validated(self):
        values = scenario().to_dict()
        values["crop_stages"] = [{
            "name": "Vegetative", "days": 20, "et0_mm": 40, "crop_coefficient": 0.8,
            "rainfall_mm": 30, "rainfall_effectiveness_fraction": 0.8,
            "irrigation_mm": 20, "irrigation_efficiency_fraction": 0.9, "ky": 0.5,
        }]
        result = FieldScenario.from_mapping(values)
        self.assertEqual(result.crop_stages[0].name, "Vegetative")

    def test_duplicate_stage_names_and_long_seasons_are_rejected(self):
        stage = CropStage("Stage", 200, 100, 1, 0, 1, 0, 1, 0.5)
        with self.assertRaisesRegex(ValueError, "unique"):
            replace(scenario(), crop_stages=(stage, replace(stage, days=100)))
        with self.assertRaisesRegex(ValueError, "366"):
            replace(scenario(), crop_stages=(replace(stage, name="A", days=200),
                                            replace(stage, name="B", days=200)))

    def test_stage_ky_and_duration_are_validated(self):
        with self.assertRaisesRegex(ValueError, "ky"):
            CropStage("Invalid", 20, 100, 1, 0, 1, 0, 1, 3.1)
        with self.assertRaisesRegex(ValueError, "positive integer"):
            CropStage("Invalid", 0, 100, 1, 0, 1, 0, 1, 0.5)


class SimulationTests(unittest.TestCase):
    def test_aggregate_example_metrics_are_consistent(self):
        report = simulate(scenario())
        metrics = report["metrics"]
        self.assertGreater(metrics["estimated_yield_t_ha"], 0)
        self.assertLessEqual(metrics["estimated_yield_t_ha"], 6.5)
        self.assertAlmostEqual(metrics["estimated_production_t"], metrics["estimated_yield_t_ha"] * 20)
        self.assertEqual(metrics["mode"], "seasonal-aggregate")

    def test_full_aggregate_resource_sufficiency_reaches_yield_potential(self):
        value = replace(scenario(), seasonal_rainfall_mm=2000, applied_irrigation_mm=0,
                        soil_available_n_kg_ha=300, fertilizer_n_kg_ha=0)
        metrics = simulate(value)["metrics"]
        self.assertAlmostEqual(metrics["water_sufficiency_pct"], 100)
        self.assertAlmostEqual(metrics["nitrogen_sufficiency_pct"], 100)
        self.assertAlmostEqual(metrics["estimated_yield_t_ha"], value.yield_potential_t_ha)

    def test_zero_water_supply_is_safe(self):
        value = replace(scenario(), seasonal_rainfall_mm=0, applied_irrigation_mm=0,
                        initial_available_soil_water_mm=0)
        metrics = simulate(value)["metrics"]
        self.assertEqual(metrics["estimated_yield_t_ha"], 0)
        self.assertEqual(metrics["water_productivity_kg_m3"], 0)

    def test_stage_water_storage_carries_forward_and_respects_timing(self):
        report = simulate(staged_scenario())
        self.assertEqual(report["metrics"]["mode"], "stage-resolved-daily-bucket")
        self.assertAlmostEqual(report["stage_results"][0]["actual_crop_et_mm"], 40)
        self.assertAlmostEqual(report["stage_results"][0]["soil_water_end_mm"], 0)
        self.assertAlmostEqual(report["stage_results"][1]["soil_water_start_mm"], 0)
        self.assertAlmostEqual(report["stage_results"][1]["actual_crop_et_mm"], 100)
        self.assertAlmostEqual(report["metrics"]["water_yield_response_factor_pct"], 40)
        self.assertEqual(len(report["stage_results"]), 2)

    def test_stage_bucket_reports_water_above_storage_capacity(self):
        value = replace(
            scenario(),
            initial_available_soil_water_mm=40,
            soil_water_capacity_mm=100,
            crop_stages=(CropStage("Wet stage", 10, 10, 1, 200, 1, 0, 1, 0.2),),
        )
        metrics = simulate(value)["metrics"]
        self.assertGreater(metrics["unretained_water_mm"], 0)
        self.assertAlmostEqual(metrics["water_surplus_mm"], metrics["unretained_water_mm"])
        self.assertLessEqual(metrics["final_available_soil_water_mm"], 100)

    def test_stage_report_discloses_model_approximations(self):
        report = simulate(staged_scenario())
        self.assertIn("stage factors", report["model"]["water_yield_method"])
        self.assertTrue(any("multiplicative" in warning for warning in report["warnings"]))

    def test_report_explains_aggregate_model(self):
        report = simulate(scenario())
        self.assertIn("aggregate water sufficiency", report["model"]["water_yield_method"])
        self.assertTrue(report["warnings"])


class ScenarioAnalyticsTests(unittest.TestCase):
    def test_scenario_comparison_ranks_improved_water_supply(self):
        base = scenario()
        improved = replace(base, seasonal_rainfall_mm=700)
        report = compare_scenarios([
            {"name": "Baseline", "scenario": base.to_dict()},
            {"name": "More rain", "scenario": improved.to_dict()},
        ])
        self.assertEqual(report["baseline_name"], "Baseline")
        self.assertEqual(report["ranked_names"][0], "More rain")
        self.assertGreater(report["results"][1]["yield_delta_t_ha"], 0)

    def test_comparison_rejects_duplicate_names(self):
        values = scenario().to_dict()
        with self.assertRaisesRegex(ValueError, "unique"):
            compare_scenarios([
                {"name": "Same", "scenario": values},
                {"name": "same", "scenario": values},
            ])

    def test_sensitivity_returns_six_ranked_one_at_a_time_inputs(self):
        report = sensitivity_analysis(scenario())
        self.assertEqual(report["method"], "deterministic one-at-a-time sensitivity")
        self.assertEqual(len(report["results"]), 6)
        impacts = [row["max_absolute_delta_t_ha"] for row in report["results"]]
        self.assertEqual(impacts, sorted(impacts, reverse=True))

    def test_sensitivity_applies_to_stage_resolved_inputs(self):
        report = sensitivity_analysis(staged_scenario(), 0.15)
        rainfall = next(item for item in report["results"] if item["parameter"] == "seasonal_rainfall_mm")
        self.assertGreater(rainfall["high_value"], rainfall["baseline_value"])
        self.assertEqual(report["perturbation_fraction"], 0.15)

    def test_sensitivity_rejects_unreasonable_perturbations(self):
        with self.assertRaisesRegex(ValueError, "between 0.01 and 0.50"):
            sensitivity_analysis(scenario(), 0.75)


if __name__ == "__main__":
    unittest.main()
