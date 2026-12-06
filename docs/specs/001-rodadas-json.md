# Rodadas estruturadas no JSON
Uma interface precisa reproduzir a batalha sem interpretar as mensagens do terminal.
A saída JSON ganha uma lista `rounds` ordenada, com número, dano efetivo de
cada lado e vida restante ao fim da rodada. Se o inimigo for derrotado antes
do contra-ataque, o dano recebido pelo herói é `null`. Campos anteriores,
sequência aleatória, limite de rodadas e saída em texto permanecem iguais.
