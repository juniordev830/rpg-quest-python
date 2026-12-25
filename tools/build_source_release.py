"""Build a reproducible source package for private version validation.

No installation or external connection is required. This is not a release
authorization; redistribution rights must be resolved first.
"""
import argparse
import io
from pathlib import Path
import zipfile


ROOT = Path(__file__).resolve().parents[1]
FILES = (
    ".github/workflows/architecture-map.yml",
    ".github/workflows/ci.yml",
    ".vscode/mcp.json",
    ".vscode/tasks.json",
    "README.md",
    "VSCODE_SETUP.md",
    "CHANGELOG.md",
    "main.py",
    "docs/ENGENHARIA_REVERSA.md",
    "docs/GUIA_DE_VALIDACAO.md",
    "docs/specs/001-rodadas-json.md",
    "docs/specs/replay-local.md",
    "docs/specs/texto-terminal-legado.md",
    "tests/test_architecture_diagram.py",
    "tests/test_bidi_controls.py",
    "tests/test_character_stat_bounds.py",
    "tests/test_cli.py",
    "tests/test_distinct_combatants.py",
    "tests/test_main.py",
    "tests/test_name_validation.py",
    "tests/test_package.py",
    "tests/test_replay_file.py",
    "tests/test_replay_hardening.py",
    "tests/test_round_log.py",
    "tests/test_text_encoding.py",
    "tools/build_source_release.py",
    "tools/update_architecture.py",
)


def build(output: Path) -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        for name in sorted(FILES):
            source = ROOT / name
            if not source.is_file() or source.is_symlink():
                raise ValueError(f"Missing or linked source file: {name}")
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, source.read_bytes())
    with output.open("xb") as target:
        target.write(buffer.getbuffer())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new source ZIP path")
    args = parser.parse_args()
    try:
        build(args.output)
    except (OSError, ValueError) as error:
        parser.exit(2, f"Could not create source ZIP: {error}\n")


if __name__ == "__main__":
    main()
