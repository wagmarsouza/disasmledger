import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_ROOT / "scripts" / "validate_wake_census.py"


def load_module():
    spec = importlib.util.spec_from_file_location("validate_wake_census", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class WakeCensusTests(unittest.TestCase):
    def make_project(self, root: Path, census_text: str | None) -> tuple[Path, Path]:
        project = root / "project"
        memory = project / "Memoria"
        census = memory / "Censo"
        map_path = memory / "Mapa" / "mapa_unificado.md"
        census.mkdir(parents=True)
        map_path.parent.mkdir(parents=True)
        (memory / "wake_0007.md").write_text("wake 7\n", encoding="utf-8")
        map_path.write_text("mapa\n", encoding="utf-8")
        if census_text is not None:
            (census / "censo_wake_0007.md").write_text(census_text, encoding="utf-8")
        return project, map_path

    def test_accepts_zero_progress_bar(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            project, map_path = self.make_project(
                Path(temp),
                "Cobertura funcional: cobertura indeterminada\n"
                "▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒   0,0%  (0/5)\n",
            )
            result = module.validate(project, 7, map_path)
            self.assertTrue(result["ok"], result["errors"])
            self.assertEqual(1, len(result["bars"]))

    def test_rejects_missing_census_or_bar(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            project, map_path = self.make_project(Path(temp), None)
            missing = module.validate(project, 7, map_path)
            self.assertFalse(missing["ok"])
            self.assertTrue(any("censo ausente" in error for error in missing["errors"]))

            census = project / "Memoria" / "Censo" / "censo_wake_0007.md"
            census.write_text("Cobertura funcional: cobertura indeterminada\n", encoding="utf-8")
            no_bar = module.validate(project, 7, map_path)
            self.assertFalse(no_bar["ok"])
            self.assertTrue(any("sem barra" in error for error in no_bar["errors"]))

    def test_cli_forces_utf8_under_cp1252_environment(self):
        with tempfile.TemporaryDirectory() as temp:
            project, map_path = self.make_project(
                Path(temp),
                "Cobertura funcional: cobertura indeterminada\n"
                "██████▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒   20,0%  (1/5)\n",
            )
            env = os.environ.copy()
            env["PYTHONIOENCODING"] = "cp1252"
            completed = subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--project", str(project), "--wake", "7", "--map", str(map_path)],
                capture_output=True,
                env=env,
                check=False,
            )
            self.assertEqual(0, completed.returncode, completed.stderr.decode("utf-8", errors="replace"))
            payload = json.loads(completed.stdout.decode("utf-8"))
            self.assertTrue(payload["ok"])


if __name__ == "__main__":
    unittest.main()
