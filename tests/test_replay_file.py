import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


MAIN = Path(__file__).resolve().parents[1] / "main.py"


class ReplayFileTests(unittest.TestCase):
    def cli(self, *args):
        return subprocess.run(
            [sys.executable, str(MAIN), *args],
            capture_output=True, timeout=10,
        )

    def test_duplicate_decoded_key_is_not_silently_overridden(self):
        payload = br'{"hero":{"name":"Ficticio"},"max_rounds":1,"replay":{"seed":"1","s\u0065ed":"2","enemy":"orc"}}'
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "replay.json"
            path.write_bytes(payload)
            file_result = self.cli("--replay", str(path), "--format", "json")
            stdin_result = subprocess.run(
                [sys.executable, str(MAIN), "--replay", "-", "--format", "json"],
                input=payload, capture_output=True, timeout=10,
            )
            for result in (file_result, stdin_result):
                self.assertEqual((result.returncode, result.stdout), (2, b""))
                self.assertIn(b"duplicate JSON field", result.stderr)
            self.assertEqual(path.read_bytes(), payload)

    def test_replays_report_from_stdin(self):
        original = self.cli("--seed", "42", "--hero-name", "Herói 🛡", "--format", "json")
        self.assertEqual(original.returncode, 0, original.stderr)
        repeated = subprocess.run(
            [sys.executable, str(MAIN), "--replay", "-", "--format", "json"],
            input=b"\xef\xbb\xbf" + original.stdout, capture_output=True, check=False,
        )
        self.assertEqual(repeated.returncode, 0, repeated.stderr)
        self.assertEqual(repeated.stdout, original.stdout)

    def test_rejects_oversized_replay_from_stdin_without_output(self):
        repeated = subprocess.run(
            [sys.executable, str(MAIN), "--replay", "-", "--format", "json"],
            input=b" " * (2 * 1024 * 1024 + 1), capture_output=True, check=False,
        )
        self.assertEqual((repeated.returncode, repeated.stdout), (2, b""))
        self.assertIn(b"exceeds 2 MiB", repeated.stderr)

    def test_replays_only_parameters_and_preserves_source(self):
        for seed_args in ([], ["--seed", "-12345678901234567890123456789"]):
            with self.subTest(seed_args=seed_args), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "relatorio.json"
                first = self.cli("--hero-name", "Herói de Papel", "--enemy", "orc",
                                 "--rounds", "2", "--format", "json", *seed_args)
                self.assertEqual(first.returncode, 0, first.stderr)
                # The report is data, not a source of runtime state.
                document = json.loads(first.stdout)
                document["hero"]["hp"] = 0
                document["outcome"] = "IGNORAR"
                document["events"] = []
                document["rounds"] = []
                source = json.dumps(document, ensure_ascii=False).encode("utf-8")
                path.write_bytes(source)
                repeated = self.cli("--replay", str(path), "--format", "json")
                self.assertEqual(repeated.returncode, 0, repeated.stderr)
                self.assertEqual(repeated.stdout, first.stdout)
                text = self.cli("--replay", str(path))
                self.assertEqual(text.returncode, 0, text.stderr)
                self.assertIn(b"Result:", text.stdout)
                self.assertEqual(path.read_bytes(), source)

    def test_replays_utf8_report_with_bom(self):
        first = self.cli("--hero-name", "Herói de Papel", "--enemy", "orc",
                         "--seed", "42", "--format", "json")
        self.assertEqual(first.returncode, 0, first.stderr)
        source = json.dumps(json.loads(first.stdout), ensure_ascii=False).encode("utf-8-sig")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "relatorio.json"
            path.write_bytes(source)
            repeated = self.cli("--replay", str(path), "--format", "json")
            self.assertEqual(repeated.returncode, 0, repeated.stderr)
            self.assertEqual(repeated.stdout, first.stdout)
            self.assertEqual(path.read_bytes(), source)

    def test_invalid_report_and_explicit_overrides_fail_without_output(self):
        base = {"hero": {"name": "Personagem Fictício"}, "max_rounds": 1,
                "replay": {"seed": "1", "enemy": "goblin"}}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "relatorio.json"
            def rejected(payload, *args):
                path.write_bytes(payload)
                actual = self.cli("--replay", str(path), "--format", "json", *args)
                self.assertEqual(actual.returncode, 2, actual.stderr)
                self.assertEqual(actual.stdout, b"")
                self.assertNotIn(b"Traceback", actual.stderr)
                self.assertEqual(path.read_bytes(), payload)
                return actual.stderr

            for section, field, value in (
                ("replay", "seed", None), ("replay", "seed", 1),
                ("replay", "seed", "1e3"), ("replay", "enemy", "desconhecido"),
                ("hero", "name", False), ("hero", "name", " "),
                ("", "max_rounds", True), ("", "max_rounds", 1001),
                ("", "max_rounds", "1"),
            ):
                with self.subTest(field=field, value=value):
                    document = copy.deepcopy(base)
                    (document[section] if section else document)[field] = value
                    rejected(json.dumps(document).encode())
            old = dict(base)
            del old["replay"]
            rejected(json.dumps(old).encode())
            rejected(b"{")
            rejected(json.dumps(base).encode("utf-16"))
            good = json.dumps(base).encode()
            rejected(good.ljust(2 * 1024 * 1024 + 1, b" "))
            for override in (("--seed", "1"), ("--rounds", "1"),
                             ("--hero-name", "Papel"), ("--enemy", "goblin")):
                self.assertIn(b"--replay cannot be combined", rejected(good, *override))
            missing = self.cli("--replay", str(path.with_name("ausente.json")))
            self.assertEqual(missing.returncode, 2)
            self.assertEqual(missing.stdout, b"")
            self.assertNotIn(b"Traceback", missing.stderr)

    def test_replay_refuses_incomplete_unicode_but_preserves_complete_emoji(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "relatorio.json"
            report = {"hero": {}, "max_rounds": 1, "replay": {"seed": "1", "enemy": "goblin"}}
            for name in ("Personagem\ud800", "Personagem\udfff"):
                report["hero"]["name"] = name
                original = json.dumps(report).encode("ascii")
                path.write_bytes(original)
                result = self.cli("--replay", str(path), "--format", "json")
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(result.stdout, b"")
                self.assertIn(b"complete Unicode", result.stderr)
                self.assertEqual(path.read_bytes(), original)

            report["hero"]["name"] = "Heroína 🛡"
            original = json.dumps(report, ensure_ascii=True).encode("ascii")
            path.write_bytes(original)
            result = self.cli("--replay", str(path), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["hero"]["name"], "Heroína 🛡")
            self.assertEqual(path.read_bytes(), original)
