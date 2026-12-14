# Prometheus · Checkpoints e recuperação

Pesquisa reproduzível no Intel Celeron N4020. Os dois estudos avaliam a troca
entre custo de gravação e trabalho perdido após interrupção de processo,
sem testar perda de energia. Não se trata do estudo de observação do HELIOS.

| Evidência | Estudo |
| --- | --- |
| [Campanha pareada](paired/n4020/RESULTADOS.md) | 480 pares, 960 execuções, 46.080 blocos finais conferidos. |
| [Campanha fatorial](factorial/n4020/RESULTADOS.md) | 144 quartetos, 576 execuções, 27.648 blocos finais conferidos. |

O cruzamento exploratório em ~157 KiB da campanha pareada **não se reproduziu**
na grade densa da campanha fatorial. As condições estudadas não estabelecem
um limiar universal nem separam causalmente o custo das faltas de página.

Para regenerar as tabelas e verificações a partir dos dados versionados:

```sh
make reproduce-prometheus-paired reproduce-prometheus-factorial
```

A coleta nova tem requisitos separados, descritos nos protocolos
[pareado](paired/README.md) e [fatorial](factorial/README.md). Este comando
reproduz a análise, não a coleta em outra máquina.
As origens são os [PRs #9](https://github.com/kingmaker-lab/Projeto-Limiar/pull/9)
e [#10](https://github.com/kingmaker-lab/Projeto-Limiar/pull/10).

### Verificação independente em 14/12/2026

Em um ambiente isolado, os dois alvos `make` conferiram **12 hashes do acervo** e regeneraram **oito arquivos de análise** idênticos aos versionados: quatro da campanha pareada (incluindo tabela, cruzamentos e gráfico) e quatro da fatorial. O código e os dados analisados correspondem ao diretório [`experiments/checkpoint` na revisão verificada](https://github.com/kingmaker-lab/Projeto-Limiar/tree/6097215971222e300baf93466ffef653ca70f7ba/experiments/checkpoint).

A conferência reproduz a análise a partir da coleta arquivada. Não repete a bancada do N4020, não indica comportamento sob perda de energia e não transforma o cruzamento exploratório em uma recomendação universal.
