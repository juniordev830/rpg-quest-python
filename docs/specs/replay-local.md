# Repetir uma partida por relatório local

- `--replay arquivo.json` lê um relatório UTF-8 de até 2 MiB. Só recupera
  `hero.name`, `max_rounds`, `replay.seed` (texto decimal) e `replay.enemy`;
  o jogo recomeça do zero no motor instalado. Eventos, resultado e HP são ignorados.
- Não combina com `--hero-name`, `--enemy`, `--seed` ou `--rounds`.
  `--format` permanece independente e o padrão continua sendo texto.
- Dados ausentes ou de tipo incorreto (inclusive semente nula e rodada
  booleana), relatório ilegível e excesso de tamanho retornam 2, sem
  saída de jogo nem alteração no arquivo. O intervalo de rodadas é 1–1000.
- Inteiros literais e a semente decimal são limitados a 4096 dígitos
  (o limite do ambiente Python, quando menor, também se aplica).
- Constantes não pertencentes ao JSON (`NaN`, `Infinity`, `-Infinity`) e
  chaves repetidas são recusadas mesmo em campos ignorados.
- Caminhos regulares são verificados antes e depois de abrir; se a entrada
  mudar para FIFO durante a abertura em POSIX, a leitura não bloqueia.
  A entrada padrão explícita aceita pipe.
- A reprodução idêntica exige a mesma versão do jogo e do Python.
