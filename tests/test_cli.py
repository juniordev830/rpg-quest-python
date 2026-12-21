import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "main.py"


class BattleCliTests(unittest.TestCase):
    def test_seeded_game_replays_and_uses_selected_names(self):
        args = [sys.executable, str(SCRIPT), "--hero-name", "João", "--enemy", "orc", "--seed", "42"]
        first = subprocess.run(args, capture_output=True, text=True, encoding="utf-8")
        second = subprocess.run(args, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(first.returncode, 0)
        self.assertEqual(first.stdout, second.stdout)
        self.assertIn("João vs Orc Guard", first.stdout)
        self.assertIn("Result:", first.stdout)

    def test_json_output_is_machine_readable_and_replayable(self):
        args = [sys.executable, str(SCRIPT), "--hero-name", "João", "--enemy", "orc",
                "--seed", "42", "--format", "json"]
        first = subprocess.run(args, capture_output=True, text=True, encoding="utf-8")
        second = subprocess.run(args, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout, second.stdout)
        result = json.loads(first.stdout)
        self.assertIn(result["winner"], ("João", "Orc Guard", "Draw"))
        self.assertEqual(result["hero"]["name"], "João")
        self.assertEqual(result["enemy"]["name"], "Orc Guard")
        self.assertLessEqual(result["hero"]["hp"], result["hero"]["max_hp"])
        self.assertTrue(result["events"])
        self.assertIn("Battle started", result["events"][0])

    def test_json_distinguishes_draw_from_winner_named_draw(self):
        args = [sys.executable, str(SCRIPT), "--hero-name", "Draw",
                "--enemy", "goblin", "--seed", "42", "--format", "json"]
        for rounds, outcome in (("1", "draw"), ("10", "hero_win")):
            with self.subTest(rounds=rounds):
                result = subprocess.run([*args, "--rounds", rounds], capture_output=True,
                                        text=True, encoding="utf-8", timeout=10)
                self.assertEqual(result.returncode, 0, result.stderr)
                payload = json.loads(result.stdout)
                self.assertEqual(payload["winner"], "Draw")
                self.assertEqual(payload["outcome"], outcome)

    def test_json_output_survives_a_legacy_stdout_encoding(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--hero-name", "João", "--seed", "42", "--format", "json"],
            capture_output=True, env={**os.environ, "PYTHONIOENCODING": "cp1252"},
        )

        self.assertEqual(result.returncode, 0, result.stderr.decode("cp1252"))
        output = json.loads(result.stdout.decode("ascii"))
        self.assertEqual(output["hero"]["name"], "João")
        self.assertTrue(output["events"][0].startswith("⚔️"))

    def test_json_records_generated_seed_and_enemy_for_replay(self):
        args = [sys.executable, str(SCRIPT), "--hero-name", "João", "--enemy", "orc",
                "--rounds", "2", "--format", "json"]
        first = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", check=True)
        payload = json.loads(first.stdout)
        self.assertEqual(payload["replay"]["enemy"], "orc")
        self.assertRegex(payload["replay"]["seed"], r"^[0-9]+$")
        replay = subprocess.run([*args, "--seed", payload["replay"]["seed"]],
                                capture_output=True, text=True, encoding="utf-8", check=True)
        self.assertEqual(first.stdout, replay.stdout)

    def test_json_preserves_explicit_seed_as_lossless_decimal(self):
        for seed in ("0", "-9007199254740993"):
            with self.subTest(seed=seed):
                result = subprocess.run(
                    [sys.executable, str(SCRIPT), "--seed", seed, "--format", "json"],
                    capture_output=True, text=True, encoding="utf-8", check=True,
                )
                self.assertEqual(json.loads(result.stdout)["replay"],
                                 {"seed": seed, "enemy": "goblin"})

    def test_invalid_round_limits_are_cli_errors_without_traceback(self):
        for value in ("0", "-1", "1001", "abc"):
            for output_format in ("text", "json"):
                with self.subTest(rounds=value, format=output_format):
                    result = subprocess.run(
                        [sys.executable, str(SCRIPT), "--rounds", value, "--format", output_format],
                        capture_output=True, text=True, encoding="utf-8",
                    )
                    self.assertEqual(result.returncode, 2)
                    self.assertIn("error:", result.stderr)
                    self.assertIn("rounds", result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
                    self.assertFalse(result.stdout)

    def test_upper_round_limit_is_accepted(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--rounds", "1000", "--seed", "42", "--format", "json"],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["max_rounds"], 1000)
    def test_enemy_catalog_lists_stats_without_running_a_battle(self):
        args = [sys.executable, str(SCRIPT), "--list-enemies"]
        result = subprocess.run([*args, "--format", "json"], capture_output=True,
                                text=True, encoding="utf-8", timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual([enemy["id"] for enemy in data], ["goblin", "orc", "spider"])
        self.assertEqual(data[1], {"id": "orc", "name": "Orc Guard",
                                   "hp": 70, "attack": 15, "defense": 4})
        plain = subprocess.run(args, capture_output=True, text=True, timeout=10)
        self.assertEqual(plain.returncode, 0, plain.stderr)
        self.assertIn("orc: Orc Guard", plain.stdout)
        self.assertNotIn("Battle started", plain.stdout)
        invalid = subprocess.run([*args, "--rounds", "2"], capture_output=True,
                                 text=True, timeout=10)
        self.assertEqual(invalid.returncode, 2)
        self.assertFalse(invalid.stdout)

    def test_enemy_catalog_can_select_one_enemy_without_combat(self):
        args = [sys.executable, str(SCRIPT), "--list-enemies", "--enemy", "orc"]
        result = subprocess.run([*args, "--format", "json"], capture_output=True,
                                text=True, encoding="utf-8", timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), [
            {"id": "orc", "name": "Orc Guard", "hp": 70, "attack": 15, "defense": 4}
        ])
        plain = subprocess.run(args, capture_output=True, text=True, check=True, timeout=10)
        self.assertEqual(plain.stdout.splitlines(), ["orc: Orc Guard (HP: 70, attack: 15, defense: 4)"])
        for invalid_args in (["--list-enemies", "--enemy", "dragon"], [*args[2:], "--seed", "1"]):
            with self.subTest(invalid_args=invalid_args):
                invalid = subprocess.run([*args[:2], *invalid_args], capture_output=True, timeout=10)
                self.assertEqual(invalid.returncode, 2)
                self.assertFalse(invalid.stdout)

    def test_invalid_enemy_and_blank_name_are_rejected(self):
        for args in (["--enemy", "dragon"], ["--hero-name", "  "]):
            with self.subTest(args=args):
                result = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)
                self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
