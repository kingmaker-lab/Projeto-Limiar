# Benchmarks do Polyglot

No Debian 13, instale GCC, G++, Go, JDK, Node.js, jq e GNU time. Execute na raiz do repositório.

```bash
bash polyglot/benchmarks/run.sh > candidato.json
bash polyglot/benchmarks/compare.sh baseline.json candidato.json
```

As sete cargas sintéticas têm tamanhos fixos. O relatório JSON registra commit, sistema, versões, flags, tempo de relógio e pico de RSS. Cada medição inclui inicialização do processo, leitura e escrita. A compilação e a geração de entradas ficam fora do tempo medido. O CI guarda o JSON da execução como artefato.

O comparador exige o mesmo ambiente declarado e a mesma lista de cargas. Ele sinaliza uma diferença acima de 25% com margem de 50 ms para tempo ou 1 MiB para RSS. O sinal pede investigação. Compare em máquinas equivalentes, com carga semelhante, e repita antes de atribuir a diferença ao código. O CI publica as amostras e a comparação entre commits é executada com dois relatórios.
