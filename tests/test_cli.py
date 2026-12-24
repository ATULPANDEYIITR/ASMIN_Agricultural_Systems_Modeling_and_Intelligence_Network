from pathlib import Path
import subprocess
import sys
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


if __name__ == "__main__":
    unittest.main()
