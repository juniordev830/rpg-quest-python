"""Regression checks for replay data and terminal-facing Unicode."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from main import Character, MAX_REPLAY_BYTES


MAIN = Path(__file__).resolve().parents[1] / "main.py"
VALID = b'{"hero":{"name":"Ficticio"},"max_rounds":1,"replay":{"seed":"42","enemy":"orc"}}'


class ReplayHardeningTests(unittest.TestCase):
    def cli(self, *args, payload=None, env=None):
        return subprocess.run(
            [sys.executable, str(MAIN), *args], input=payload,
            capture_output=True, timeout=5, env=env,
        )

    def test_nonstandard_json_constants_do_not_pass_as_valid_reports(self):
        for token in (b"NaN", b"Infinity", b"-Infinity"):
            with self.subTest(token=token):
                payload = VALID[:-1] + b',"ignored":' + token + b'}'
                result = self.cli("--replay", "-", "--format", "json", payload=payload)
                self.assertEqual((result.returncode, result.stdout), (2, b""))
                self.assertIn(b"valid UTF-8 JSON", result.stderr)
                self.assertNotIn(b"Traceback", result.stderr)

    def test_seed_length_limit_is_independent_of_python_int_conversion_limit(self):
        env = {**os.environ, "PYTHONINTMAXSTRDIGITS": "0"}
        too_long = "9" * 4097
        result = self.cli("--seed", too_long, "--format", "json", env=env)
        self.assertEqual((result.returncode, result.stdout), (2, b""))
        self.assertIn(b"4096", result.stderr)
        self.assertNotIn(too_long.encode(), result.stderr)
        payload = VALID.replace(b'"42"', json.dumps(too_long).encode())
        result = self.cli("--replay", "-", "--format", "json", payload=payload, env=env)
        self.assertEqual((result.returncode, result.stdout), (2, b""))
        self.assertIn(b"4096", result.stderr)
        payload = VALID[:-1] + b',"ignored":' + too_long.encode() + b'}'
        result = self.cli("--replay", "-", "--format", "json", payload=payload, env=env)
        self.assertEqual((result.returncode, result.stdout), (2, b""))
        self.assertIn(b"numeric limits", result.stderr)
        limit = "-" + "9" * 4096
        result = self.cli("--seed", limit, "--format", "json", env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["replay"]["seed"], limit)
        repeated = self.cli("--replay", "-", "--format", "json", payload=result.stdout, env=env)
        self.assertEqual(repeated.stdout, result.stdout)

    def test_maximum_report_size_exactly_accepted(self):
        result = self.cli("--replay", "-", "--format", "json",
                          payload=VALID.ljust(MAX_REPLAY_BYTES, b" "))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["replay"]["seed"], "42")

    def test_terminal_controls_are_rejected_before_simulation(self):
        for char in ("\x85", "\x9b", "\u2028", "\u2029", "\u061c", "\u200e", "\u200f"):
            with self.subTest(char=repr(char)):
                name = "A" + char + "B"
                with self.assertRaises(ValueError):
                    Character(name, 10, 2, 1)
                result = self.cli("--hero-name", name,
                                  env={**os.environ, "PYTHONIOENCODING": "latin1:strict"})
                self.assertEqual((result.returncode, result.stdout), (2, b""))
                self.assertNotIn(b"Traceback", result.stderr)

    def test_unrecognized_argument_cannot_inject_terminal_controls(self):
        result = self.cli("--unknown\x9b\u202e\narg",
                          env={**os.environ, "PYTHONIOENCODING": "latin1:strict"})
        self.assertEqual((result.returncode, result.stdout), (2, b""))
        self.assertIn(br"--unknown\x9b\u202e\narg", result.stderr)
        self.assertNotIn(b"\x9b", result.stderr)
        self.assertNotIn(b"\narg", result.stderr)

    def test_joined_emoji_and_non_ascii_letters_remain_valid(self):
        name = "מִיכָאֵל 👩‍💻"
        result = self.cli("--hero-name", name, "--format", "json", "--seed", "42")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["hero"]["name"], name)

    @unittest.skipUnless(hasattr(os, "mkfifo") and hasattr(os, "O_NONBLOCK"), "POSIX FIFO")
    def test_opened_replay_is_checked_after_path_replacement(self):
        # Force the old check-then-open race deterministically, without relying on timing.
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "replay.json"
            path.write_bytes(VALID)
            # Do not hang the test runner on vulnerable code. The subprocess
            # injects the replaced path, and its timeout detects the old race.
            script = (
                "from pathlib import Path; import os; from unittest.mock import patch;"
                "from main import load_replay; "
                "p=Path(" + repr(str(path)) + "); original=Path.is_file\n"
                "def replace(target):\n"
                "  accepted=original(target); target.unlink(); os.mkfifo(target); return accepted\n"
                "with patch.object(Path, 'is_file', replace):\n"
                "  try: load_replay(p, {'orc': None})\n"
                "  except ValueError: print('rejected')\n"
                "  else: print('accepted')\n"
            )
            run = subprocess.run([sys.executable, "-c", script],
                                 cwd=MAIN.parent, capture_output=True, timeout=2)
            self.assertEqual((run.returncode, run.stdout), (0, b"rejected\n"), run.stderr)
            self.assertTrue(path.exists())
            result = self.cli("--replay", str(path), "--format", "json")
            self.assertEqual((result.returncode, result.stdout), (2, b""))
