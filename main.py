import argparse
import json
import random
import sys
import unicodedata


def validated_name(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Character name cannot be empty.")
    name = value.strip()
    if len(name) > 80 or any(
        ord(char) < 32 or ord(char) == 127
        or unicodedata.bidirectional(char) in {
            "LRE", "RLE", "LRO", "RLO", "PDF", "LRI", "RLI", "FSI", "PDI"
        }
        for char in name
    ):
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
        rounds = int(raw)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("rounds must be an integer from 1 to 1000") from exc
    if not 1 <= rounds <= 1000:
        raise argparse.ArgumentTypeError("rounds must be between 1 and 1000")
    return rounds


def print_battle_text(message: str) -> None:
    """Keep the terminal's encoding and escape only unrepresentable characters."""
    try:
        print(message)
    except UnicodeEncodeError:
        encoding = sys.stdout.encoding or "ascii"
        print(message.encode(encoding, errors="backslashreplace").decode(encoding))


def main():
    parser = argparse.ArgumentParser(description="Simulate a turn-based RPG battle")
    parser.add_argument("--hero-name", default="Knight Arthur", help="hero's display name")
    parser.add_argument("--enemy", choices=("goblin", "orc", "spider"), default="goblin")
    parser.add_argument("--seed", type=int, help="replay a battle with a fixed random seed")
    parser.add_argument("--rounds", type=valid_rounds, default=10, help="maximum combat rounds (1-1000)")
    parser.add_argument("--format", choices=("text", "json"), default="text", help="battle output format")
    args = parser.parse_args()
    try:
        hero_name = validated_name(args.hero_name)
    except ValueError as error:
        parser.error(str(error))

    enemies = {
        "goblin": ("Goblin Berserker", 40, 12, 2),
        "orc": ("Orc Guard", 70, 15, 4),
        "spider": ("Cave Spider", 30, 10, 1),
    }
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
