import argparse
import json
import os
from pathlib import Path
import random
import re
import stat
import sys
import unicodedata


__version__ = "0.1.0"
MAX_INTEGER_DIGITS = 4096


def unsafe_terminal_character(char: str) -> bool:
    """Reject terminal controls, line separators and explicit bidi controls."""
    return (
        unicodedata.category(char) in {"Cc", "Cs", "Zl", "Zp"}
        or char in "\u061c\u200e\u200f"
        or unicodedata.bidirectional(char) in {
            "LRE", "RLE", "LRO", "RLO", "PDF", "LRI", "RLI", "FSI", "PDI"
        }
    )


class TerminalArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        # argparse can echo unrecognized arguments verbatim in diagnostics.
        super().error("".join(
            ascii(char)[1:-1] if unsafe_terminal_character(char) else char
            for char in message
        ))


def validated_name(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Character name cannot be empty.")
    name = value.strip()
    if any(0xD800 <= ord(char) <= 0xDFFF for char in name):
        raise ValueError("Character name must contain complete Unicode characters.")
    if len(name) > 80 or any(unsafe_terminal_character(char) for char in name):
        raise ValueError("Character name must be at most 80 visible characters.")
    return name


class Character:
    """A combatant with bounded health and basic combat attributes."""

    def __init__(self, name: str, hp: int, attack: int, defense: int):
        name = validated_name(name)
        for attribute, value in (("hp", hp), ("attack", attack), ("defense", defense)):
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError(f"{attribute} must be an integer.")
        if hp <= 0 or hp > 1_000_000_000:
            raise ValueError("Maximum health must be between 1 and 1000000000.")
        if not (0 <= attack <= 1_000_000_000 and 0 <= defense <= 1_000_000_000):
            raise ValueError("Attack and defense must be between 0 and 1000000000.")

        self.name = name.strip()
        self.max_hp = hp
        self.hp = hp
        self.attack = attack
        self.defense = defense

    def is_alive(self) -> bool:
        return self.hp > 0

    def take_damage(self, dmg: int) -> int:
        if isinstance(dmg, bool) or not isinstance(dmg, int):
            raise TypeError("Damage must be an integer.")
        if dmg < 0:
            raise ValueError("Damage cannot be negative.")

        effective_dmg = max(1, dmg - self.defense)
        actual_dmg = min(self.hp, effective_dmg)
        self.hp -= actual_dmg
        return actual_dmg


def battle(
    hero: Character, monster: Character, rng=None, max_rounds: int = 10, emit=print,
    *, on_round=None,
) -> str:
    """Run a bounded combat; optionally emit a structured record after each round."""
    if isinstance(max_rounds, bool) or not isinstance(max_rounds, int):
        raise TypeError("max_rounds must be an integer.")
    if max_rounds < 1 or max_rounds > 1000:
        raise ValueError("max_rounds must be between 1 and 1000.")
    if hero is monster:
        raise ValueError("Combatants must be distinct characters.")
    if not hero.is_alive() or not monster.is_alive():
        raise ValueError("Both combatants must be alive when a battle starts.")

    rng = random if rng is None else rng
    emit(f"⚔️ Battle started: {hero.name} vs {monster.name}")
    rounds = 0

    while hero.is_alive() and monster.is_alive() and rounds < max_rounds:
        rounds += 1
        damage = hero.attack + rng.randint(1, 5)
        dealt = monster.take_damage(damage)
        emit(
            f"Round {rounds}: {hero.name} deals {dealt} damage to "
            f"{monster.name} (Monster HP: {monster.hp})"
        )

        received = None
        if monster.is_alive():
            monster_damage = monster.attack + rng.randint(1, 3)
            received = hero.take_damage(monster_damage)
            emit(
                f"Round {rounds}: {monster.name} deals {received} damage to "
                f"{hero.name} (Hero HP: {hero.hp})"
            )

        if on_round is not None:
            on_round({
                "number": rounds,
                "damage_to_enemy": dealt,
                "damage_to_hero": received,
                "hero_hp": hero.hp,
                "enemy_hp": monster.hp,
            })

    if hero.is_alive() and monster.is_alive():
        return "Draw"
    return hero.name if hero.is_alive() else monster.name


def valid_rounds(raw: str) -> int:
    """Parse the CLI round limit before running a battle."""
    try:
        rounds = bounded_integer(raw)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("rounds must be an integer from 1 to 1000") from exc
    if not 1 <= rounds <= 1000:
        raise argparse.ArgumentTypeError("rounds must be between 1 and 1000")
    return rounds


def bounded_integer(raw: str) -> int:
    """Bound decimal conversion even if Python's own integer limit is disabled."""
    normalized = raw.strip()
    digits = normalized[1:] if normalized.startswith(("+", "-")) else normalized
    if len(digits) > MAX_INTEGER_DIGITS:
        raise ValueError("integer text exceeds 4096 characters excluding its sign")
    return int(normalized)


def valid_seed(raw: str) -> int:
    try:
        return bounded_integer(raw)
    except ValueError as error:
        raise argparse.ArgumentTypeError(
            "seed must be an integer with at most 4096 characters excluding its sign"
        ) from error


def print_battle_text(message: str) -> None:
    """Keep the terminal's encoding and escape only unrepresentable characters."""
    try:
        print(message)
    except UnicodeEncodeError:
        encoding = sys.stdout.encoding or "ascii"
        print(message.encode(encoding, errors="backslashreplace").decode(encoding))


MAX_REPLAY_BYTES = 2 * 1024 * 1024


class DuplicateReplayField(ValueError):
    pass


def replay_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateReplayField("replay report has a duplicate JSON field")
        result[key] = value
    return result


def reject_json_constant(token: str) -> None:
    raise ValueError("replay report contains a nonstandard JSON constant")


def load_replay(path: Path, enemies: dict, *, stdin=None) -> tuple[str, str, int, int]:
    """Read the four CLI parameters; never restore results or character state."""
    try:
        if stdin is not None:
            raw = stdin.read(MAX_REPLAY_BYTES + 1)
        else:
            if not path.is_file():
                raise ValueError("replay requires a regular JSON report")
            # A regular path can be replaced between the check and open.
            # Nonblocking open prevents a substituted FIFO from hanging on POSIX;
            # inspect the opened descriptor rather than trusting the path.
            flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
            with os.fdopen(os.open(path, flags), "rb") as report:
                if not stat.S_ISREG(os.fstat(report.fileno()).st_mode):
                    raise ValueError("replay requires a regular JSON report")
                raw = report.read(MAX_REPLAY_BYTES + 1)
    except OSError as error:
        raise ValueError("could not read replay report") from error
    if len(raw) > MAX_REPLAY_BYTES:
        raise ValueError("replay report exceeds 2 MiB")
    try:
        document = json.loads(
            raw.decode("utf-8-sig"), object_pairs_hook=replay_object,
            parse_constant=reject_json_constant, parse_int=bounded_integer,
        )
    except DuplicateReplayField:
        raise
    except (ValueError, RecursionError) as error:
        raise ValueError("replay report must be valid UTF-8 JSON within numeric limits") from error

    if not isinstance(document, dict):
        raise ValueError("replay report must be a JSON object")
    hero = document.get("hero")
    replay = document.get("replay")
    if not isinstance(hero, dict) or not isinstance(replay, dict):
        raise ValueError("replay report is missing hero or replay metadata")
    name = validated_name(hero.get("name"))
    enemy = replay.get("enemy")
    if not isinstance(enemy, str) or enemy not in enemies:
        raise ValueError("replay report has an unknown enemy")
    rounds = document.get("max_rounds")
    if type(rounds) is not int or not 1 <= rounds <= 1000:
        raise ValueError("replay report rounds must be an integer from 1 to 1000")
    raw_seed = replay.get("seed")
    if not isinstance(raw_seed, str) or re.fullmatch(r"-?[0-9]+", raw_seed) is None:
        raise ValueError("replay report seed must be decimal text")
    try:
        seed = bounded_integer(raw_seed)
    except ValueError as error:
        raise ValueError("replay report seed is invalid or exceeds 4096 digits") from error
    return name, enemy, seed, rounds


def main():
    enemies = {
        "goblin": ("Goblin Berserker", 40, 12, 2),
        "orc": ("Orc Guard", 70, 15, 4),
        "spider": ("Cave Spider", 30, 10, 1),
    }
    parser = TerminalArgumentParser(description="Simulate a turn-based RPG battle")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--hero-name", help="hero's display name")
    parser.add_argument("--enemy", choices=tuple(enemies), help="choose an opponent or filter the enemy catalog")
    parser.add_argument("--seed", type=valid_seed, help="replay a battle with a fixed random seed")
    parser.add_argument("--rounds", type=valid_rounds, help="maximum combat rounds (1-1000)")
    parser.add_argument("--format", choices=("text", "json"), default="text", help="battle output format")
    parser.add_argument("--replay", help="repeat from a local JSON report or - for standard input")
    parser.add_argument("--list-enemies", action="store_true", help="list enemy stats without starting combat")
    args = parser.parse_args()
    if args.list_enemies:
        if any(item is not None for item in (args.hero_name, args.seed, args.rounds, args.replay)):
            parser.error("--list-enemies accepts only --enemy and --format options")
        entries = enemies.items() if args.enemy is None else [(args.enemy, enemies[args.enemy])]
        if args.format == "json":
            print(json.dumps([
                {"id": key, "name": name, "hp": hp, "attack": attack, "defense": defense}
                for key, (name, hp, attack, defense) in entries
            ], ensure_ascii=True))
        else:
            for key, (name, hp, attack, defense) in entries:
                print_battle_text(f"{key}: {name} (HP: {hp}, attack: {attack}, defense: {defense})")
        return
    try:
        if args.replay is not None:
            if any(item is not None for item in (args.hero_name, args.enemy, args.seed, args.rounds)):
                raise ValueError("--replay cannot be combined with --hero-name, --enemy, --seed or --rounds")
            hero_name, args.enemy, args.seed, args.rounds = load_replay(
                Path(args.replay), enemies, stdin=sys.stdin.buffer if args.replay == "-" else None,
            )
        else:
            hero_name = validated_name(args.hero_name if args.hero_name is not None else "Knight Arthur")
            args.enemy = args.enemy or "goblin"
            args.rounds = args.rounds or 10
    except ValueError as error:
        parser.error(str(error))

    hero = Character(hero_name, hp=100, attack=18, defense=5)
    monster = Character(*enemies[args.enemy])
    if args.format == "json":
        seed = args.seed if args.seed is not None else random.SystemRandom().getrandbits(64)
        rng = random.Random(seed)
        events = []
        rounds = []
        winner = battle(
            hero, monster, rng, max_rounds=args.rounds,
            emit=events.append, on_round=rounds.append,
        )
        if not hero.is_alive():
            outcome = "enemy_win"
        elif not monster.is_alive():
            outcome = "hero_win"
        else:
            outcome = "draw"
        print(json.dumps({
            "winner": winner,
            "outcome": outcome,
            "hero": {"name": hero.name, "hp": hero.hp, "max_hp": hero.max_hp},
            "enemy": {"name": monster.name, "hp": monster.hp, "max_hp": monster.max_hp},
            "max_rounds": args.rounds,
            "replay": {"seed": str(seed), "enemy": args.enemy},
            "events": events,
            "rounds": rounds,
        }, ensure_ascii=True))
    else:
        rng = random.Random(args.seed) if args.seed is not None else random
        winner = battle(hero, monster, rng, max_rounds=args.rounds, emit=print_battle_text)
        print_battle_text(f"🏆 Result: {winner}")


if __name__ == "__main__":
    main()
