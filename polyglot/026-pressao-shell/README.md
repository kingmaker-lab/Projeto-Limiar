# Pressão · intervalo PSI

Compara dois instantes dos contadores Linux de pressão de CPU, memória e I/O.
Somente leitura, sem root, sem rede, sem serviço e sem persistência de dados.
Requer `sh`, `awk` e `sleep`. Exemplo:

```sh
sh pressure.sh --json 2
sh test.sh
```

`stall_us` é a diferença em microssegundos entre as duas leituras. Zero é
uma leitura válida. Fonte ausente, contador que diminuiu ou boot que não
pôde ser confirmado produzem `null`, não zero. O identificador de boot não
é emitido. `sleep_seconds` é o intervalo solicitado, não um cronômetro de
precisão. Os três recursos são lidos sequencialmente; não calcule um
percentual supondo amostragem simultânea ou duração exata. CPU `full` não
é interpretado na visão global; ver [documentação do Linux](https://docs.kernel.org/accounting/psi.html).
Isso não mede temperatura, falha física ou comprometimento, nem identifica processos.
Uma leitura em contêiner descreve só o procfs visível, não o Debian remoto.

Códigos: 0 com ao menos uma medição válida, 1 para argumento inválido,
2 quando nenhuma série é comparável, 3 para falha ao esperar. Use
`SHROUD_PROC_ROOT` com caminho absoluto apenas para testes com fixtures;
o padrão real é `/proc`. Contadores acima de 15 dígitos não são usados,
para manter a subtração exata nas implementações usuais de awk.

Licença [MIT](../LICENSE).
