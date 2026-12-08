# Saída de texto em terminais legados

O modo de texto é o padrão. Se a codificação de stdout não representar
todos os símbolos, a batalha deve ser exibida até o resultado, sem traceback.

- Os caracteres representáveis continuam intactos. Os demais aparecem como
  escapes Unicode (por exemplo, o emoji de troféu em stdout Latin-1).
- Em UTF-8, as mensagens e os símbolos continuam iguais.
- A codificação do JSON, os resultados com semente e a API Python não mudam.
