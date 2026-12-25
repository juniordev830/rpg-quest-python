# RPG Quest Python

**Navegação** · [Funcionalidades atuais](#funcionalidades-atuais) · [Requisitos](#requisitos) · [Executar](#executar) · [Código e estudo](docs/ENGENHARIA_REVERSA.md)

Candidato à versão local **0.1.0** de um simulador de combate por turnos em Python, criado para praticar orientação a objetos, estado de personagens e cálculo de dano.

## Funcionalidades atuais

- Personagens com vida, ataque e defesa.
- Validação de atributos básicos dos personagens.
- Redução de dano conforme a defesa, com dano mínimo de um ponto.
- Combate em rodadas com valores aleatórios de dano.
- Limite padrão de dez rodadas, configurável de 1 a 1000; se ambos continuarem vivos, o resultado é `Draw`.
- Exibição do combate e do resultado no terminal.
- Escolha do nome do herói e de um entre três inimigos pela linha de comando.
- Semente opcional para reproduzir uma batalha com os mesmos valores aleatórios.
- Exportação opcional de resultado JSON para integrar outras interfaces.
- Testes automatizados para atributos, dano, vitória, combate inválido e empate por limite de rodadas.

O README descreve somente o comportamento implementado em `main.py`; inventário, equipamentos e progressão de experiência ainda não fazem parte do protótipo.

## Requisitos

- Python 3.10+ (recomendado um runtime ainda mantido, como 3.12 ou 3.13)
- Nenhuma dependência externa para a versão atual

## Executar

```bash
python main.py --version
python main.py
python main.py --hero-name João --enemy orc --seed 42
python main.py --hero-name João --enemy orc --seed 42 --format json
```

Com `--format json`, a saída é um objeto JSON válido contendo `winner`, `outcome`, estado final de `hero` e `enemy` (nome, vida atual e máxima), `max_rounds` e `events` (mensagens do combate). Use `outcome` para distinguir `hero_win`, `enemy_win` e `draw` sem interpretar nomes de personagens. O campo `winner` mantém o formato anterior. A exportação usa escapes JSON para preservar acentos e símbolos em ambientes com codificação legada. O padrão continua sendo `--format text`, compatível com a saída antiga. Com a mesma `--seed`, a simulação gera resultados reproduzíveis, úteis para integrar uma interface web ou testar a lógica.

O JSON inclui também `rounds`: cada item traz número da rodada, dano efetivo
(`damage_to_enemy`, `damage_to_hero`) e HP restante (`hero_hp`, `enemy_hp`).
`damage_to_hero` é `null` quando a rodada termina antes do contra-ataque.
As mensagens legíveis continuam disponíveis em `events`.

No modo texto, caracteres que a codificação do terminal não suporta aparecem
como escapes Unicode em vez de interromper a batalha. Em UTF-8, os símbolos
continuam sendo exibidos normalmente.

As opções de inimigo são `goblin`, `orc` e `spider`. Use a mesma semente para reproduzir a sequência de dano. O argumento `--rounds` aceita somente inteiros de **1 a 1000**; entradas inválidas exibem uma mensagem de uso e saem com código 2, sem traceback, tanto em texto quanto em JSON.

### Consultar os adversários

Use `python main.py --list-enemies` para ver os identificadores, vida inicial,
ataque e defesa dos adversários sem iniciar uma batalha. Acrescente
`--format json` para receber uma lista de objetos com `id`, `name`, `hp`,
`attack` e `defense`. Com `python main.py --list-enemies --enemy orc --format json`,
a lista contém apenas o Orc Guard, sem iniciar combate. Semente, número de
rodadas, nome do herói e replay não se aplicam ao catálogo.

## Regras de combate e integração

O herói começa com 100 HP, ataque 18 e defesa 5. A tabela abaixo descreve os adversários definidos em `main.py`:

| Inimigo | HP | Ataque | Defesa |
| --- | ---: | ---: | ---: |
| goblin | 40 | 12 | 2 |
| orc | 70 | 15 | 4 |
| spider | 30 | 10 | 1 |

Em cada rodada, o herói ataca primeiro, somando de 1 a 5 ao ataque. Se o monstro sobreviver, responde com ataque acrescido de 1 a 3. A defesa reduz o dano, com mínimo de 1, limitado à vida restante. `battle()` altera o HP dos personagens recebidos; crie novas instâncias para repetir um combate desde o início. O parâmetro `emit` permite capturar mensagens sem imprimir no terminal.

Após aparar as bordas, nomes são limitados a 80 caracteres e não podem conter controles Unicode C0/C1, separadores de linha/parágrafo, controles bidirecionais explícitos nem unidades substitutas isoladas. Acentos, escrita de diferentes idiomas e emojis completos continuam aceitos. Diagnósticos da CLI escapam controles em argumentos desconhecidos. Vida máxima deve ser positiva; ataque e defesa devem ser inteiros não negativos, sem booleanos. A CLI rejeita entradas inválidas com código 2.

Para salvar uma simulação reproduzível em arquivo:

```bash
python main.py --hero-name Arthur --enemy orc --seed 42 --rounds 20 --format json > batalha.json
```

A semente aceita texto inteiro de até 4096 caracteres antes da conversão, excluindo sinal e espaços nas bordas. O limite do próprio Python, quando menor, também é respeitado. O JSON registra `replay.seed` (uma string decimal que preserva sementes grandes) e `replay.enemy` (a chave da opção de inimigo). Sem `--seed`, a versão JSON sorteia e registra uma semente para aquela simulação. Para repetir, passe esses valores a `--seed` e `--enemy`, use `hero.name` com `--hero-name` e `max_rounds` com `--rounds`, na mesma versão do jogo e do Python.

Use `python main.py --replay batalha.json --format json` para repetir a
simulação sem copiar esses parâmetros. O comando só lê os metadados de um
relatório UTF-8 de até 2 MiB, com ou sem BOM (marca de codificação); eventos,
HP e resultado salvos são ignorados. Objetos JSON com chaves repetidas são
recusados, mesmo quando uma chave usa escapes Unicode: o replay não escolhe
silenciosamente entre dois valores.
Inteiros literais com mais de 4096 dígitos e constantes inválidas do JSON (`NaN`, `Infinity`, `-Infinity`) são recusadas, mesmo em campos ignorados. Para caminhos de arquivo, a CLI verifica também o descritor aberto e, em POSIX, impede bloqueio em FIFO que substitua o caminho entre a verificação e a abertura. O stdin explícito continua aceitando um pipe; feche a entrada ao concluir a transmissão.
Não combine com `--hero-name`, `--enemy`, `--seed` ou `--rounds`. Relatórios
antigos sem os metadados de replay não podem ser usados. O comando repete a
simulação no motor instalado e não garante o mesmo resultado em versões
diferentes do jogo ou do Python.

Para conectar duas execuções sem arquivo temporário, use `--replay -` para
ler a entrada padrão. O limite de 2 MiB e as mesmas regras de validação se
aplicam; use `--replay ./-` para abrir um arquivo literalmente chamado `-`.

```bash
python main.py --enemy orc --seed 42 --format json | python main.py --replay - --format json
```

Nomes com caracteres Unicode incompletos são rejeitados antes da simulação;
acentos e emojis completos continuam válidos.

## Testes

```bash
python -m unittest discover -s tests -v
```

## Pacote local, segurança e licença

Não é necessário instalar bibliotecas com pip. Para verificar a versão em uma
cópia nova, execute `python main.py --version`. Para preparar internamente um
ZIP do código, testes, ferramentas e documentos selecionados:

```bash
python tools/build_source_release.py rpg-quest-python-0.1.0.zip
python -m zipfile -t rpg-quest-python-0.1.0.zip
python -m zipfile -e rpg-quest-python-0.1.0.zip validacao/
cd validacao
python main.py --version
python -m unittest discover -s tests -v
```

O ZIP usa lista explícita de arquivos, ordem, permissões e datas fixas,
sem compressão variável; duas cópias do mesmo código geram bytes iguais.
Não substitui um arquivo de saída existente. Logs, replays locais,
credenciais e ambientes virtuais ficam de fora. O fluxo principal não
envia dados nem acessa a rede; a reprodução usa dados locais e não
reescreve o relatório recebido. Para voltar a uma versão testada, extraia
o ZIP anterior em outra pasta e confira sua versão; replays entre versões
diferentes do motor/Python podem mudar.

O repositório não declara uma licença de redistribuição. Não há
dependências externas exigidas para executar o simulador nem ativos
gráficos/sonoros de terceiros no pacote, mas isso não autoriza
redistribuição ou venda do código. A decisão de licença e a confirmação
dos direitos do titular permanecem pendentes. Não há lançamento comercial.

## Estrutura

| Caminho | Responsabilidade |
| --- | --- |
| [main.py](main.py) | Interface de terminal, regras e replay |
| [tests/](tests/) | Testes do domínio, CLI, replay, mapa e pacote |
| [tools/](tools/) | Gerador do mapa e pacote-fonte |
| [docs/](docs/) | Guias de validação e especificações |
| [CHANGELOG.md](CHANGELOG.md) | Histórico de alterações |
| [VSCODE_SETUP.md](VSCODE_SETUP.md) | Configuração de edição |

## Desempenho e limitações

O combate é limitado a 1000 rodadas e o replay a 2 MiB. Em uma medição
local (Linux x86-64, CPython 3.12.16, 100 execuções fictícias de 1000 rodadas
com saída descartada), a mediana foi 1,811 ms e o máximo 6,797 ms. Trata-se
de uma medida do motor na máquina de teste, não uma garantia para outros
dispositivos. O guia de validação registra como repetir. Não há instalação
de servidor, banco de dados ou aplicação gráfica; o usuário controla os
arquivos de relatório e sua privacidade.

## Mapa de arquitetura

<!-- mapa-arquitetura: referencia-2026-12-17 -->
```mermaid
flowchart TD
  subgraph painel["RPG QUEST · FLUXO DA APLICAÇÃO"]
    direction TB
    n_main("Interface de terminal<br/>main.py · main")
    n_Character("Vida, ataque e defesa<br/>main.py · Character")
    n_TerminalArgumentParser("Diagnósticos seguros do terminal<br/>main.py · TerminalArgumentParser")
    n_battle("Simulação por turnos<br/>main.py · battle")
    n_load_replay("Leitura de replay local<br/>main.py · load_replay")
    n_print_battle_text("Saída em texto<br/>main.py · print_battle_text")
    n_valid_rounds("Limite de rodadas<br/>main.py · valid_rounds")
    n_valid_seed("Validação da semente<br/>main.py · valid_seed")
    n_validated_name("Validação de nomes<br/>main.py · validated_name")
    n_unsafe_terminal_character("Controles Unicode<br/>main.py · unsafe_terminal_character")
    n_DuplicateReplayField("Diagnóstico de campos repetidos<br/>main.py · DuplicateReplayField")
    n_bounded_integer("Limite de conversão numérica<br/>main.py · bounded_integer")
    n_reject_json_constant("Rejeição de constantes JSON inválidas<br/>main.py · reject_json_constant")
    n_replay_object("Leitura de chaves JSON<br/>main.py · replay_object")
    n_main -->|cria os participantes| n_Character
    n_main -->|usa| n_TerminalArgumentParser
    n_main -->|executa os turnos| n_battle
    n_main -->|lê parâmetros salvos| n_load_replay
    n_main -->|exibe resultado| n_print_battle_text
    n_main -->|usa| n_valid_rounds
    n_main -->|usa| n_valid_seed
    n_main -->|usa| n_validated_name
    n_Character -->|usa| n_validated_name
    n_TerminalArgumentParser -->|usa| n_unsafe_terminal_character
    n_battle -->|recebe os participantes| n_Character
    n_load_replay -->|usa| n_DuplicateReplayField
    n_load_replay -->|usa| n_bounded_integer
    n_load_replay -->|usa| n_reject_json_constant
    n_load_replay -->|usa| n_replay_object
    n_load_replay -->|usa| n_validated_name
    n_valid_rounds -->|usa| n_bounded_integer
    n_valid_seed -->|usa| n_bounded_integer
    n_validated_name -->|usa| n_unsafe_terminal_character
    n_replay_object -->|usa| n_DuplicateReplayField
  end
  style painel fill:#e4e8fb,stroke:#9b8cba,color:#232642
  classDef card fill:#f1f3ff,stroke:#8b80ad,color:#222440,stroke-width:1.4px
  class n_main,n_Character,n_TerminalArgumentParser,n_battle,n_load_replay,n_print_battle_text,n_valid_rounds,n_valid_seed,n_validated_name,n_unsafe_terminal_character,n_DuplicateReplayField,n_bounded_integer,n_reject_json_constant,n_replay_object card
  linkStyle default stroke:#796394,stroke-width:1.5px
```
<!-- fim-mapa-arquitetura -->

O [arquivo principal](main.py) contém a interface e as regras. O catálogo consulta os adversários sem executar turnos. Um [replay](docs/specs/replay-local.md) reaproveita parâmetros de entrada de um relatório, sem modificar o arquivo nem confiar no resultado nele armazenado. Os [testes da CLI](tests/test_cli.py) exercitam os comandos na entrada real.

### Atualizar o mapa

O mapa é gerado a partir das referências estáticas alcançáveis em `main.py`.
Mude o código e execute `python tools/update_architecture.py` no mesmo PR.
O comando `python tools/update_architecture.py --check` verifica o resultado
sem escrever; a CI executa essa verificação. O mapa não tenta deduzir
chamadas dinâmicas nem representa alterações que não mudem a estrutura.

Na `main`, o GitHub Actions regenera o diagrama quando mudam o código, o
README ou a configuração do gerador. Se houver diferenças, publica um patch
como artefato e tenta abrir um PR de documentação. Não grava na `main`.
A criação de PR depende das permissões de Actions do repositório; os checks
do PR criado com `GITHUB_TOKEN` podem precisar de aprovação. Se a criação
for recusada, o patch ainda pode ser baixado da execução para revisão.

## Próximas melhorias

- Separar regras de combate e interface de terminal.
- Ampliar a validação de tipos dos atributos de entrada.

## Objetivo de aprendizagem

O projeto é um exercício incremental de Python. A prioridade é manter regras simples, testar os casos extremos e documentar cada funcionalidade conforme for implementada.

## Validação e manutenção

Consulte o [guia técnico de validação](docs/GUIA_DE_VALIDACAO.md) antes de alterar o código: ele reúne os comandos, casos de regressão e limites atuais do projeto.

## Código e roteiro de estudo

Como manter o combate determinístico em um teste que lida com ações aleatórias? O [guia de engenharia reversa](docs/ENGENHARIA_REVERSA.md) reúne o mapa dos módulos e uma pergunta técnica baseada no projeto.

Mantido por [João Junior](https://github.com/juniordev830).
