# Protocolos de pesquisa do Limiar

O [portal do Projeto Limiar](https://workshop-limiar.wolfpackworkshop.workers.dev/) apresenta as publicações. Os links abaixo apontam para as revisões do The Workshop que registram os resultados e preservam a procedência.

| Protocolo | Publicação versionada |
| --- | --- |
| ICARUS | [Seis experimentos e resultados do Ciclo I](https://github.com/kingmaker-lab/The-Workshop./commit/8418d6a0d399c6e3a1d688c2e9e80a2730ba1fff) |
| ATHENA | [Resultados exploratórios e artigo v0.2](https://github.com/kingmaker-lab/The-Workshop./commit/e513ff97b1f16d310d1d9781f4de72af143b0bca) |
| GAUSS, ATLAS e OMEGA | [Resultados e artigo v1](https://github.com/kingmaker-lab/The-Workshop./commit/14a93df38c10de66f3233c98092ee093d23b892b) |

## PROMETHEUS: duas linhas de pesquisa

- **HELIOS v0.2 · custo de observação (ICARUS):** versão histórica descrita no [portal](https://workshop-limiar.wolfpackworkshop.workers.dev/#prometheus). O ensaio passivo mede o custo de observar o sistema, não o de persistir checkpoints.
- **Checkpoints e recuperação · Intel Celeron N4020:** as campanhas surgiram nos PRs históricos #9/#10. O [PR #14](https://github.com/kingmaker-lab/Projeto-Limiar/pull/14) reúne apenas os checkpoints e seus alvos de reprodução, separados das outras frentes.
  - [Campanha pareada](https://github.com/kingmaker-lab/Projeto-Limiar/blob/1ad4a4eb03a962df72c892a4e7e8a348466c13f4/experiments/checkpoint/paired/n4020/RESULTADOS.md) ([PR #9](https://github.com/kingmaker-lab/Projeto-Limiar/pull/9)): 480 pares, 960 execuções e 46.080 blocos finais verificados. Com falha única no bloco 32 de 48 e sem I/O concorrente, a vazão mediana do adaptativo ganhou 49,9% em 4 KiB (IC 95% pontual: +14,2% a +66,6%) e perdeu 18,4% em 1 MiB (−25,7% a −8,2%).
  - [Campanha fatorial 2 × 2](https://github.com/kingmaker-lab/Projeto-Limiar/blob/bc93223a972e41406a46e04a2a8fa88c5db42d3b/experiments/checkpoint/factorial/n4020/RESULTADOS.md) ([PR #10](https://github.com/kingmaker-lab/Projeto-Limiar/pull/10), baseado no #9): 144 quartetos, 576 execuções e 27.648 blocos finais verificados. A grade mais densa **não reproduziu** o ponto de empate exploratório estimado em ~157 KiB no pareado. Com falha única, o efeito combinado permaneceu positivo nas medianas de 128, 160, 192 e 256 KiB. Os resultados não estabelecem um limiar universal nem isolam causalmente o efeito das faltas de página.
  - [Trilha de recuperação contínua](https://github.com/kingmaker-lab/Projeto-Limiar/tree/09a0a7215fae698062b2c9f4be5ec3c2e9ca5fbc/prometheus/real): banco SQLite real, com relatórios separados de [falhas contínuas](https://github.com/kingmaker-lab/Projeto-Limiar/blob/09a0a7215fae698062b2c9f4be5ec3c2e9ca5fbc/prometheus/real/continuous.md) e [custo de recomputação](https://github.com/kingmaker-lab/Projeto-Limiar/blob/09a0a7215fae698062b2c9f4be5ec3c2e9ca5fbc/prometheus/real/block-cost.md). Não somar suas medições às campanhas pareada ou fatorial.

Os relatórios incluem os dados e comandos de reprodução. No commit `bc93223`, `make reproduce-prometheus-paired reproduce-prometheus-factorial` reconstrói as análises e compara as saídas com os artefatos versionados; isso não equivale a repetir a coleta em outro hardware.

## CERBERUS Fase II · Resiliência sob recursos limitados

- [EXP-CER-II-001: snapshot SQLite, âncora e recuperação](../cerberus/phase-ii/docs/experiment-001-snapshot.md): testes de correção, sem métricas N4020.
- [EXP-CER-II-002: O Custo da Sobrevivência](../cerberus/phase-ii/docs/experiment-002-recovery-cost.md): desenho pré-registrado, comparações entre estratégias, instrumentação e perfil smoke CI. **A coleta no N4020 ainda não foi executada**.
- [ADR 004](../cerberus/phase-ii/docs/adr/004-cadencias-e-custo-de-recuperacao.md): hipótese, alternativas, limitações e critérios de reavaliação.
