"""Guard against mixing FD versions or changing estimation settings on rerun."""
import importlib.util
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "Baseline Regression"
SPEC = importlib.util.spec_from_file_location("fd_version_rerun", BASE / "code/run_fd_version_reruns.py")
RUNNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RUNNER)


class FDVersionSelection(unittest.TestCase):
    def setUp(self):
        self.base = json.loads((BASE / "config/baseline_common.json").read_text())
        self.settings = json.loads((BASE / "config/fd_version_reruns.json").read_text())

    def test_selection_only_changes_fd_input_and_column(self):
        original = json.loads(json.dumps(self.base))
        for version, selector in self.settings["versions"].items():
            resolved = RUNNER.resolve_version(base_config=self.base, selector=selector)
            self.assertEqual(resolved["input_z_panel"], selector["input_z_panel"])
            self.assertEqual(resolved["z_column_bp"], selector["z_column_bp"])
            for field in self.base:
                if field not in {"input_z_panel", "z_column_bp"}:
                    self.assertEqual(resolved[field], original[field])
        self.assertEqual(self.base, original)

    def test_version_cannot_override_fixed_effects(self):
        selector = dict(self.settings["versions"]["in_sample_filled"])
        selector["fixed_effects"] = ["company", "target_id"]
        with self.assertRaises(ValueError):
            RUNNER.resolve_version(base_config=self.base, selector=selector)

    def test_output_paths_keep_two_versions_and_old_results_separate(self):
        for folder in self.settings["model_folders"] + self.settings["interaction_folders"]:
            gap = RUNNER.version_output(analysis_folder=folder, version="with_gaps")
            filled = RUNNER.version_output(analysis_folder=folder, version="in_sample_filled")
            self.assertNotEqual(gap, filled)
            self.assertEqual(gap.parent, (BASE / folder / "output").resolve())
            self.assertEqual(filled.parent, gap.parent)
            self.assertNotEqual(gap, gap.parent)
        with self.assertRaises(ValueError):
            RUNNER.version_output(analysis_folder="Revision Probability", version="unknown")
        with self.assertRaises(ValueError):
            RUNNER.version_output(analysis_folder="../../other-project", version="with_gaps")


if __name__ == "__main__":
    unittest.main(verbosity=2)
