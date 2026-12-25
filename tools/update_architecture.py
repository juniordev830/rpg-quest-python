"""Build the README graph from static references in the CLI module."""
import argparse
import ast
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- mapa-arquitetura: referencia-2026-12-17 -->"
END = "<!-- fim-mapa-arquitetura -->"
LABELS = {
    "main": "Interface de terminal",
    "battle": "Simulação por turnos",
    "Character": "Vida, ataque e defesa",
    "load_replay": "Leitura de replay local",
    "validated_name": "Validação de nomes",
    "print_battle_text": "Saída em texto",
    "valid_rounds": "Limite de rodadas",
    "replay_object": "Leitura de chaves JSON",
    "DuplicateReplayField": "Diagnóstico de campos repetidos",
    "TerminalArgumentParser": "Diagnósticos seguros do terminal",
    "unsafe_terminal_character": "Controles Unicode",
    "reject_json_constant": "Rejeição de constantes JSON inválidas",
    "bounded_integer": "Limite de conversão numérica",
    "valid_seed": "Validação da semente",
}
ROLES = {
    ("main", "battle"): "executa os turnos",
    ("main", "load_replay"): "lê parâmetros salvos",
    ("main", "Character"): "cria os participantes",
    ("battle", "Character"): "recebe os participantes",
    ("main", "print_battle_text"): "exibe resultado",
}


def render(source):
    tree = ast.parse(source)
    definitions = {
        item.name: item for item in tree.body
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        and re.fullmatch(r"[A-Za-z_]\w*", item.name, re.ASCII)
    }
    if "main" not in definitions:
        raise ValueError("Ponto de entrada main não encontrado; revise o mapa.")
    seen = {"main"}
    queue = ["main"]
    edges = []
    for name in queue:
        refs = sorted({
            node.id for node in ast.walk(definitions[name])
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)
            and node.id in definitions and node.id != name
        })
        for target in refs:
            edges.append((name, target))
            if target not in seen:
                seen.add(target)
                queue.append(target)
    lines = ["```mermaid", "flowchart TD",
             '  subgraph painel["RPG QUEST · FLUXO DA APLICAÇÃO"]', "    direction TB"]
    for name in queue:
        label = LABELS.get(name, "Componente interno")
        lines.append(f'    n_{name}("{label}<br/>main.py · {name}")')
    for origin, target in edges:
        role = ROLES.get((origin, target), "usa")
        lines.append(f"    n_{origin} -->|{role}| n_{target}")
    lines += ["  end",
              "  style painel fill:#e4e8fb,stroke:#9b8cba,color:#232642",
              "  classDef card fill:#f1f3ff,stroke:#8b80ad,color:#222440,stroke-width:1.4px",
              "  class " + ",".join("n_" + name for name in queue) + " card"]
    if edges:
        lines.append("  linkStyle default stroke:#796394,stroke-width:1.5px")
    return "\n".join([*lines, "```"])


def replace_diagram(readme, diagram):
    blocks = re.compile(r"(?m)^" + re.escape(START) + r"\r?\n```mermaid\r?\n[\s\S]*?^```(?=\r?\n|$)(?:\r?\n" + re.escape(END) + r")?")
    if readme.count(START) != 1 or len(list(blocks.finditer(readme))) != 1:
        raise ValueError("Não encontrei exatamente um bloco de arquitetura no README.")
    match = blocks.search(readme)
    _, newline, _ = match.group().partition("\n")
    newline = "\r\n" if "\r\n" in match.group() else newline
    content = newline.join([START, *diagram.splitlines(), END])
    return readme[:match.start()] + content + readme[match.end():]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="report drift without writing")
    args = parser.parse_args()
    path = ROOT / "README.md"
    try:
        original = path.read_bytes().decode("utf-8")
        updated = replace_diagram(original, render((ROOT / "main.py").read_text(encoding="utf-8")))
    except (OSError, ValueError, SyntaxError) as err:
        parser.exit(2, f"mapa: {err}\n")
    if updated == original:
        return 0
    if args.check:
        parser.exit(1, "Mapa desatualizado: rode python tools/update_architecture.py\n")
    path.write_bytes(updated.encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
