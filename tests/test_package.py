"""Check versioned source archive behavior without external dependencies."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from main import __version__
from tools.build_source_release import FILES, build


class SourcePackageTests(unittest.TestCase):
    def test_reproducible_archive_and_extracted_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first, second = root / "first.zip", root / "second.zip"
            build(first)
            build(second)
            original = hashlib.sha256(first.read_bytes()).digest()
            self.assertEqual(original, hashlib.sha256(second.read_bytes()).digest())
            with self.assertRaises(FileExistsError):
                build(first)
            self.assertEqual(original, hashlib.sha256(first.read_bytes()).digest())
            extracted = root / "extracted"
            with zipfile.ZipFile(first) as archive:
                self.assertIsNone(archive.testzip())
                self.assertEqual(archive.namelist(), sorted(FILES))
                archive.extractall(extracted)

            def run(*args, payload=None):
                return subprocess.run(
                    [sys.executable, "main.py", *args], cwd=extracted,
                    input=payload, capture_output=True, timeout=5, check=True,
                ).stdout

            self.assertEqual(run("--version").decode().strip(), f"main.py {__version__}")
            first_run = run("--seed", "42", "--enemy", "orc", "--format", "json")
            self.assertEqual(first_run, run("--replay", "-", "--format", "json", payload=first_run))
            self.assertEqual(json.loads(first_run)["outcome"], "hero_win")
            enemies = json.loads(run("--list-enemies", "--format", "json"))
            self.assertEqual([enemy["id"] for enemy in enemies], ["goblin", "orc", "spider"])
