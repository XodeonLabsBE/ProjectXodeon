import subprocess
import sys
import unittest
from pathlib import Path


RECOVERED_DIR = Path(__file__).resolve().parent
LAUNCHER = RECOVERED_DIR / "hoofdprogramma.decompiled.py"
BYTECODE = RECOVERED_DIR / "hoofdprogramma.pyc"


class RecoveredLauncherTests(unittest.TestCase):
    def test_recovered_artifacts_exist(self):
        self.assertTrue(LAUNCHER.is_file())
        self.assertTrue(BYTECODE.is_file())

    def test_launcher_is_valid_python(self):
        compile(LAUNCHER.read_text(encoding="utf-8"), str(LAUNCHER), "exec")

    def test_launcher_starts_terminal_and_accepts_exit(self):
        result = subprocess.run(
            [sys.executable, str(LAUNCHER)],
            input="exit\n",
            text=True,
            capture_output=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ProjectXodeon", result.stdout)
        self.assertIn("ProjectXodeon>", result.stdout)


if __name__ == "__main__":
    unittest.main()
