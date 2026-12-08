import os
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]


class TextEncodingTests(unittest.TestCase):
    def simulate(self, encoding):
        return subprocess.run(
            [sys.executable, str(ROOT / "main.py"), "--hero-name", "Ária",
             "--enemy", "orc", "--rounds", "1", "--seed", "42"],
            env={**os.environ, "PYTHONIOENCODING": f"{encoding}:strict"},
            capture_output=True, timeout=10,
        )

    def test_text_uses_escapes_only_for_unsupported_symbols(self):
        utf8 = self.simulate("utf-8")
        latin1 = self.simulate("latin1")
        self.assertEqual(utf8.returncode, 0, utf8.stderr)
        self.assertEqual(latin1.returncode, 0, latin1.stderr)
        self.assertEqual(latin1.stderr, b"")
        self.assertIn("⚔️ Battle started: Ária", utf8.stdout.decode("utf-8"))
        self.assertIn("🏆 Result: Draw", utf8.stdout.decode("utf-8"))
        self.assertIn("Ária".encode("latin1"), latin1.stdout)
        self.assertEqual(
            latin1.stdout, utf8.stdout.decode("utf-8").encode("latin1", "backslashreplace")
        )
