import json
from dataclasses import replace
from pathlib import Path
import unittest
from asmin.engine import FieldScenario, simulate

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "data" / "example_scenario.json"


def scenario():
    return FieldScenario.from_mapping(json.loads(EXAMPLE.read_text(encoding="utf-8")))


class ScenarioValidationTests(unittest.TestCase):
    def test_example_scenario_loads(self):
        value = scenario()
        self.assertEqual(value.field_name, "North Farm")
        self.assertEqual(value.crop_name, "Maize")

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


class SimulationTests(unittest.TestCase):
    def test_example_metrics_are_consistent_and_bounded(self):
        report = simulate(scenario())
        metrics = report["metrics"]
        self.assertGreater(metrics["estimated_yield_t_ha"], 0)
        self.assertLessEqual(metrics["estimated_yield_t_ha"], 6.5)
        self.assertAlmostEqual(metrics["estimated_production_t"], metrics["estimated_yield_t_ha"] * 20)
        self.assertLess(metrics["water_sufficiency_pct"], 100)
        self.assertLess(metrics["nitrogen_sufficiency_pct"], 100)

    def test_full_resource_sufficiency_reaches_yield_potential(self):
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

    def test_report_explains_model_and_limitations(self):
        report = simulate(scenario())
        self.assertIn("yield_response", report["model"])
        self.assertTrue(report["warnings"])


if __name__ == "__main__":
    unittest.main()
