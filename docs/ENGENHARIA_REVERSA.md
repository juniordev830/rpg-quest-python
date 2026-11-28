# Engenharia reversa e estudo — RPG Quest Python

## Objetivo e fluxo

Combate por turnos e cálculo de dano. main.py contém Character, battle e o ponto de entrada. O estado de vida e o processamento do combate podem ser estudados através dos testes.

**Tecnologias identificadas** · Python.

**Revisão de referência** · `b6650139fb70`.

## Mapa do código

| Caminho | Papel de leitura | Símbolos selecionados |
| --- | --- | --- |
| [main.py](../main.py) | Ponto de leitura para entrada ou composição | `validated_name`, `Character`, `Character.is_alive`, `Character.take_damage`, `battle`, `valid_rounds`, `main` |

## Configuração e referências

Referências existentes: [docs/GUIA_DE_VALIDACAO.md](GUIA_DE_VALIDACAO.md).

## Roteiro de estudo e desenvolvimento

1. Comece pelo fluxo descrito acima e localize seus pontos de entrada no mapa. Acompanhe uma entrada válida até a transformação ou a resposta.
2. Abra um teste relacionado ao fluxo e descreva qual regra ele protege. Compare o tratamento esperado para entradas válidas, inválidas e nos limites.
3. Ao adicionar uma regra, determine qual módulo controla o dado e cubra o caso nesse nível. Em seguida, confira o efeito no comando, na API ou na interface de entrada.

**Pergunta de entrevista**

Como manter o combate determinístico em um teste que lida com ações aleatórias?

## Testes versionados

Arquivos para começar a leitura dos cenários de teste: [tests/test_cli.py](../tests/test_cli.py), [tests/test_main.py](../tests/test_main.py), [tests/test_name_validation.py](../tests/test_name_validation.py).

Os comandos e versões de runtime usados no CI ficam em [.github/workflows/ci.yml](../.github/workflows/ci.yml).

[Voltar ao README](../README.md).
