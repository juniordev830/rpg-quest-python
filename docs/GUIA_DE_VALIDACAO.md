# Verificação e evolução — RPG Quest Python

## Escopo confirmado

Combate de turnos em Python com semente opcional, escolha de inimigo e saída JSON.

## Localização do código

`main.py`, `tests/test_main.py`, `tests/test_cli.py`.

## Verificar localmente

`python main.py --help` para ver opções; `python -m unittest discover -s tests -v` para regressão (biblioteca padrão).

Use dados fictícios e registre no PR o comando, ambiente e resultado observado. Para projetos sem runtime instalado, marque a verificação como pendente em vez de afirmar que passou.

## Casos de regressão a cobrir

Verificar dano mínimo, empates no limite de dez rodadas, semente reproduzível, valores de defesa extremos e tratamento de entradas CLI inválidas.

## Limitações e próximo incremento

Não confundir com RPG 3D executável; a implementação da main é de terminal. Evoluir inventário somente com testes para estado e regras.

## Critérios de revisão

- [ ] O comportamento alterado está descrito com exemplo reproduzível.
- [ ] Há teste ou procedimento de validação compatível com o código real.
- [ ] Nenhuma chave, dado pessoal ou arquivo gerado foi incluído sem necessidade.
- [ ] A documentação distingue o implementado do planejado.

## Pacote, controles de terminal e replay

```bash
python -m compileall -q main.py tests tools
python -m unittest discover -s tests -v
python tools/update_architecture.py --check
python tools/build_source_release.py rpg-quest-python-0.1.0.zip
python -m zipfile -t rpg-quest-python-0.1.0.zip
```

Os testes exercitam entradas inválidas: controles Unicode (incluindo C1 e
direção explícita), constantes JSON fora do padrão, limite exato de 2 MiB,
diagnósticos de argumentos, e substituição de um caminho por FIFO em POSIX.
O teste de pacote usa dois ZIPs independentes, verifica a igualdade de SHA-256,
preservação do ZIP existente e executa catálogo e replay no ZIP extraído.
O arquivo é para validação privada; a licença ainda está pendente.

## Medição reproduzível do motor

```python
import random
import statistics
import time
from main import Character, battle

samples = []
for seed in range(100):
    hero = Character("Hero", 1_000_000_000, 1, 1_000_000_000)
    enemy = Character("Enemy", 1_000_000_000, 1, 1_000_000_000)
    start = time.perf_counter()
    assert battle(hero, enemy, random.Random(seed), max_rounds=1000,
                  emit=lambda _: None) == "Draw"
    samples.append((time.perf_counter() - start) * 1000)
    assert hero.hp == enemy.hp == 999_999_000
print(statistics.median(samples), max(samples))
```

Execute em sessão local; o resultado depende do runtime e da máquina.
Não inclui custo de inicialização do Python nem escrita no terminal.
