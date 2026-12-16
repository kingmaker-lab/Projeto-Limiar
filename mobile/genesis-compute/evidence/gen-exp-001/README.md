# GEN-EXP-001 — dois executores no PULSE Genesis

**Resultado.** Na VM Linux x86_64 usada neste ensaio, dois executores foram mais rápidos em 24/24 pares. A mediana da razão pareada B/A foi 0,538929: redução mediana relativa de 46,1%. Esse resultado é para esta configuração e esta sessão, não uma estimativa para Android, ARM ou N4020.

| Métrica | Mediana | Primeiro e terceiro quartis |
| --- | ---: | ---: |
| A: um executor, ms | 155,751 | 152,8135 a 159,6945 |
| B: dois executores, ms | 84,300 | 81,808 a 88,6365 |
| B−A por par, ms | −70,716 | −74,2165 a −66,390 |
| B/A por par | 0,538929 | 0,528172 a 0,565484 |

Diferenças medianas por ordem: −72,684 ms em AB e −69,281 ms em BA (12 pares de cada); 0 empates. Quartis por interpolação inclusiva. Foram 24 pares válidos, sem descarte ou repetição seletiva, mais dois aquecimentos excluídos.

## Desenho e validade

- Plano anterior à medição: A=1 e B=2 executores fixos, 96 tarefas × 262.144 palavras por amostra, seed 42, orçamento de área de trabalho de 4.194.304 bytes, ajuste adaptativo desligado. Sequência AB, BA, BA, AB repetida seis vezes; A e B como único aquecimento anterior.
- 48 amostras medidas e 2 aquecimentos completaram 96/96 tarefas, com checksum `8622b492731e67b0`. A observação conferiu 1 e 2 executores efetivos, respectivamente; áreas de trabalho de 2.097.152 e 4.194.304 bytes. Isso não representa RSS. As 50 linhas brutas preservam medições, parâmetros, sequência e códigos de saída.
- Linux x86_64 em VM de nuvem, AMD EPYC 9V45, 9 CPUs lógicas visíveis e 9 na afinidade. O cgroup de CPU não estava montado/legível na execução; quota e throttling permanecem desconhecidos. Sem medição térmica, de consumo de energia, de desempenho sustentado ou de memória total; uma sessão de seis segundos não estabelece generalização.
- Código de origem `ba6f85aec3582c995520e0adf4c1aa7e4ffe59c0`, com bytes verificados contra o GitHub. GCC 14.2.0 e CMake 3.31.6; build Release com `-Wall -Wextra -Wpedantic -Werror`, CTest 2/2 antes do ensaio. Executado em 2026-12-16, de 17:44:36 a 17:44:42 UTC. O cronômetro principal é o relógio monotônico interno da CLI; `outer_wall_ms` está disponível na evidência.

## Como reproduzir

Use o runner e a automação desta pasta em uma máquina Linux de teste. Não interprete o tempo absoluto como meta fora do mesmo ambiente.

```sh
git rev-parse HEAD  # confirme a revisão do runner indicada acima
cmake -S mobile/genesis-compute -B /tmp/genesis-exp001-build -DCMAKE_BUILD_TYPE=Release '-DCMAKE_C_FLAGS=-Wall -Wextra -Wpedantic -Werror'
cmake --build /tmp/genesis-exp001-build --parallel 2
ctest --test-dir /tmp/genesis-exp001-build --output-on-failure
python3 -B mobile/genesis-compute/evidence/gen-exp-001/genesis_bench_pair.py /tmp/genesis-exp001-build/pulse /tmp/genesis-exp001-nova-rodada
```

A última linha usa um diretório de saída novo. A automação limita cada processo a cinco segundos e a rodada inteira a 120 segundos, preservando erros sem substituir amostras. O arquivo `measurements.jsonl` pode ser analisado a partir de `measurement.elapsed_ms`, agrupando por `pair` e excluindo `phase=warmup`.
