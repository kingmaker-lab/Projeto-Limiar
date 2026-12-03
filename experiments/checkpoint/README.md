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
