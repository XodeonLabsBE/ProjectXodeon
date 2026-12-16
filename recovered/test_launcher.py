import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


RECOVERED_DIR = Path(__file__).resolve().parent
LAUNCHER = RECOVERED_DIR / "hoofdprogramma.decompiled.py"
BYTECODE = RECOVERED_DIR / "hoofdprogramma.pyc"
PYTHON = shutil.which("python3.12") or sys.executable


class RecoveredLauncherTests(unittest.TestCase):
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
        self.assertTrue((RECOVERED_DIR / "intern").is_dir())


if __name__ == "__main__":
    unittest.main()
