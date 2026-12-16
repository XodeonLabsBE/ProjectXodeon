import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import MagicMock, patch


RECOVERED_DIR = Path(__file__).resolve().parent
LAUNCHER = RECOVERED_DIR / "hoofdprogramma.decompiled.py"
BYTECODE = RECOVERED_DIR / "hoofdprogramma.pyc"
PYTHON = shutil.which("python3.12") or sys.executable


class RecoveredLauncherTests(unittest.TestCase):
    def load_launcher_module(self) -> ModuleType:
        spec = importlib.util.spec_from_file_location("projectxodeon_test_launcher", LAUNCHER)
        self.assertIsNotNone(spec)
        self.assertIsNotNone(spec.loader)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_recovered_artifacts_exist(self):
        self.assertTrue(LAUNCHER.is_file())
        self.assertTrue(BYTECODE.is_file())

    def test_launcher_is_valid_python(self):
        compile(LAUNCHER.read_text(encoding="utf-8"), str(LAUNCHER), "exec")

    def test_launcher_starts_terminal_and_accepts_exit(self):
        with tempfile.TemporaryDirectory(prefix="projectxodeon-launch-") as temp_dir:
            external_cwd = Path(temp_dir)
            result = subprocess.run(
                [PYTHON, str(LAUNCHER)],
                input="exit\n",
                text=True,
                capture_output=True,
                timeout=10,
                cwd=external_cwd,
            )
            self.assertFalse((external_cwd / "intern").exists())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ProjectXodeon", result.stdout)
        self.assertIn("ProjectXodeon>", result.stdout)

    def test_load_cleans_module_name_on_interrupted_load(self):
        launcher = self.load_launcher_module()
        fake_loader = MagicMock()
        fake_loader.exec_module.side_effect = KeyboardInterrupt()
        with patch.object(launcher, "SourcelessFileLoader", return_value=fake_loader), \
             patch.object(launcher, "spec_from_loader", return_value=object()), \
             patch.object(launcher, "module_from_spec", return_value=SimpleNamespace()):
            with self.assertRaises(KeyboardInterrupt):
                launcher.load_recovered_module()
        self.assertNotIn(launcher.MODULE_NAME, sys.modules)

    def test_main_restores_the_previous_working_directory(self):
        launcher = self.load_launcher_module()
        previous_cwd = Path.cwd()
        fake_module = SimpleNamespace(main=lambda: 0)
        with patch.object(launcher, "load_recovered_module", return_value=fake_module):
            self.assertEqual(launcher.main(), 0)
        self.assertEqual(Path.cwd(), previous_cwd)
        self.assertNotIn(launcher.MODULE_NAME, sys.modules)

    def test_main_rejects_a_missing_callable_entrypoint(self):
        launcher = self.load_launcher_module()
        fake_module = SimpleNamespace()
        with patch.object(launcher, "load_recovered_module", return_value=fake_module):
            with self.assertRaisesRegex(RuntimeError, "callable main"):
                launcher.main()
        self.assertNotIn(launcher.MODULE_NAME, sys.modules)


if __name__ == "__main__":
    unittest.main()
