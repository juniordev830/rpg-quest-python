import json
from pathlib import Path
import subprocess
import sys
import unittest


class RoundLogTests(unittest.TestCase):
    def run_cli(self, *args):
        result = subprocess.run(
            [sys.executable, str(Path(__file__).resolve().parents[1] / "main.py"),
             "--format", "json", "--seed", "42", *args],
            check=True, capture_output=True, text=True,
        )
        return json.loads(result.stdout)

    def test_records_nonlethal_turn_with_counterattack(self):
        report = self.run_cli("--enemy", "orc", "--rounds", "1")
        self.assertEqual(report["outcome"], "draw")
        [turn] = report["rounds"]
        self.assertEqual(turn, {
            "number": 1, "damage_to_enemy": 15, "damage_to_hero": 11,
            "hero_hp": 89, "enemy_hp": 55,
        })

    def test_final_turn_distinguishes_absent_counterattack(self):
        report = self.run_cli("--enemy", "spider")
        self.assertEqual(report["outcome"], "hero_win")
        first, final = report["rounds"]
        self.assertEqual(final["number"], 2)
        self.assertEqual(final["damage_to_enemy"], first["enemy_hp"])
        self.assertIsNone(final["damage_to_hero"])
        self.assertEqual(final["hero_hp"], first["hero_hp"])
        self.assertEqual(final["enemy_hp"], 0)
        self.assertEqual(report["hero"]["hp"], final["hero_hp"])
