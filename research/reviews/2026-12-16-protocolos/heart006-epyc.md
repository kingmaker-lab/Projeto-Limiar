# HEART_006 — repetição em nuvem, 16/12/2026

O decodificador do [Workshop fixado](https://github.com/kingmaker-lab/The-Workshop./blob/b404876bbc5fc1cfabefa0526b04a6a32a2c8738/IA/Heart/docs/heart006/README.md) foi medido no Linux x86-64 em uma VM AMD EPYC 9V45, Python 3.12.16 (9 CPUs lógicas na afinidade, cota não disponível). Foram usados os arquivos neurais originais e a mesma CLI a partir de um namespace isolado, sem inicializar outros subsistemas do Heart. Semente 2301, três aquecimentos e 21 amostras por comprimento e série, diagnóstico de atenção desligado. As duas séries em ordem invertida foram consecutivas no mesmo processo, não execuções em duas máquinas.

| Ordem | Tokens | Mediana parede (ms) | p95 parede (ms) | Mediana CPU do processo (ms) | Pico de alocação Python (bytes) |
|---|---:|---:|---:|---:|---:|
| 16→64 | 16 | 3.4109 | 4.0653 | 3.4102 | 79216 |
| 16→64 | 64 | 17.1277 | 20.5436 | 17.1244 | 303176 |
| 64→16 | 64 | 15.9828 | 16.8352 | 15.9819 | 303176 |
| 64→16 | 16 | 3.1935 | 3.6047 | 3.1921 | 79216 |

São 84 passagens cronometradas e medidas de memória separadas. Com 64 tokens, o tempo mediano de parede ficou em cerca de 5× o de 16 tokens, nas duas ordens. O pico de alocação Python cresceu de 79.216 para 303.176 bytes (3,83×), sem incluir a alocação do modelo e sem medir RSS. O p95 é de parede; a CLI não emitiu p95 de CPU.

O digest do prefixo causal `2491b6a8a3bbcffd8221b27f9fcc849872e5174559506a5d89b1430af135b240` foi idêntico nas duas demonstrações e nos arquivos publicados para N4020 e Xeon, para esta semente. Isso confirma consistência nesse controle, não equivalência de desempenho entre máquinas. O modelo tem inicialização sintética e não envolve treino, geração de texto, carga de produção ou alteração no notebook.

## Como repetir

No checkout do Workshop fixado acima, a partir de `IA/Heart`, em ambiente Linux de teste:

```sh
python3 -m scripts.heart_decoder --seed 2301 --bench --repeats 21 --lengths 16 64
python3 -m scripts.heart_decoder --seed 2301 --bench --repeats 21 --lengths 64 16
```

Esses comandos em shell iniciam processos separados; para reproduzir a ordem consecutiva no mesmo processo, chame o `main` da CLI com os dois conjuntos de argumentos nesse processo. O [arquivo JSON](./heart006-epyc.json) conserva as quatro linhas agregadas emitidas pela CLI; o ensaio não registrou as durações individuais.
