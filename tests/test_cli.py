from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "main.py"
SCENARIO = ROOT / "data" / "example_scenario.json"


class CLITests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(MAIN), *args], cwd=ROOT,
                              capture_output=True, text=True, check=False)

    def test_validate_command(self):
        result = self.run_cli("validate", "--input", str(SCENARIO))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Valid scenario", result.stdout)

    def test_simulate_json_command(self):
        result = self.run_cli("simulate", "--input", str(SCENARIO), "--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('"estimated_yield_t_ha"', result.stdout)

    def test_missing_file_returns_actionable_error(self):
        result = self.run_cli("validate", "--input", str(ROOT / "missing.json"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("Error:", result.stderr)

    def test_sensitivity_command_emits_six_parameters(self):
        result = self.run_cli("sensitivity", "--input", str(SCENARIO))
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(len(report["results"]), 6)

    def test_compare_command_ranks_scenarios(self):
        base = json.loads(SCENARIO.read_text(encoding="utf-8"))
        better = {**base, "seasonal_rainfall_mm": 700}
        payload = {
            "scenarios": [
                {"name": "Baseline", "scenario": base},
                {"name": "Higher rainfall", "scenario": better},
            ]
        }
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "comparison.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            result = self.run_cli("compare", "--input", str(path))
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["ranked_names"][0], "Higher rainfall")


if __name__ == "__main__":
    unittest.main()
