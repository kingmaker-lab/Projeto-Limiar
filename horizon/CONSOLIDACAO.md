# Consolidação da pesquisa existente · 10/12/2026

**Decisão:** usar as trilhas existentes antes de abrir novas. O Horizon reúne e avalia evidências; não toma para si os repositórios, as aplicações ou os resultados de cada protocolo. Neste corte não houve execução experimental.

## Decisões sustentadas pelo inventário atual

| O que já existe | Decisão que o Horizon aproveita | Limite que permanece |
| --- | --- | --- |
| Ícarus, incluindo a trilha de custo de observação | Contar o custo da coleta separadamente do processamento e da qualidade. Anotar máquina, carga e orçamento. | Nada estabelece o custo do futuro detector do Horizon. |
| Prometheus, pareado e fatorial | Preservar o ponto exploratório de ~157 KiB e a sua não reprodução como resultados distintos. Usar confirmação separada para qualquer novo limiar. | Não transferir aquele valor para telemetria ou para outra máquina. |
| Cerberus original, ciclos 02–04 | Usar portas e adaptadores, contratos de entrega e ADRs para documentar as fronteiras do estudo. | É uma referência de arquitetura, não um serviço transplantado para o Limiar. |
| ARES R2, C3/C4 contemporâneo e decomposição histórica | Manter referência fixa. A rodada seguinte tem uma única pergunta: em quantos lotes a troca se paga no recorte, se é que se paga? | O piloto C4 de 01/12 não teve trocas no FULL; o ganho de C3 sintético não prova ganho físico. Não juntar essas amostras ao C3/C4 do N4020 de 09/12. |
| NEXUS EXP-009 e Hermes Mercurius | Reservar as sequências de confirmação e preservar a identidade da evidência. Registrar casos excluídos e controles negativos. | Nenhum dos dois valida um detector de produção nem uma hipótese do Horizon. |

As revisões e condições de cada fonte constam no [inventário](EVIDENCIAS.md), com a interpretação na [síntese](SINTESE.md). Para ARES, consultar a [decomposição histórica](https://github.com/kingmaker-lab/The-Workshop./blob/cb24add52a1ceb9471d9d39ab516a343b2b5b44f/ares/research/exp013-r2/results/cost-decomposition-20261210/README.md) e o [plano da próxima rodada](https://github.com/kingmaker-lab/The-Workshop./blob/b7e50c0a9a917fcf8486ec9d481b26ba7e4b3d44/ares/research/exp013-r2/results/cost-decomposition-20261210/PROXIMA-RODADA.md).

## Fronteira Cerberus → Limiar

- **Cerberus original, The Workshop:** continua sendo o laboratório de arquitetura. O [ADR do ciclo 02](https://github.com/kingmaker-lab/The-Workshop./blob/81fa1987d88f778eed4efedd1bf1d156c3c506c2/Cerberus/experiments/02-layers-clean-hexagonal/docs/ADR-0002-ports-and-adapters.md) inspira separar aquisição, armazenamento e núcleo de decisão, com contratos explícitos. O [ADR do ciclo 03](https://github.com/kingmaker-lab/The-Workshop./blob/81fa1987d88f778eed4efedd1bf1d156c3c506c2/Cerberus/experiments/03-delivery-boundaries/ADR-0003-delivery-boundary.md) fornece a pergunta de pesquisa: quando repetir uma entrega, como distingui-la do efeito duplicado? Sua amostra em memória não garante entrega em produção. O [ciclo 04](https://github.com/kingmaker-lab/The-Workshop./blob/81fa1987d88f778eed4efedd1bf1d156c3c506c2/Cerberus/experiments/04-patterns-ddd-c4/ADR-0004.md) inspira registrar decisões e alternativas, sem impor o padrão como requisito universal.
- **Cerberus Fase II, Projeto Limiar:** segue responsável pelo seu próprio serviço local de configuração, com AEGIS para validar, ATLAS para ativar/versionar e PHOENIX para restaurar. Seus snapshots e provas de recuperação ficam na [trilha original da Fase II](https://github.com/kingmaker-lab/Projeto-Limiar/blob/f6ab5b0cccf0195ad131c72ab6316ffa4613bcfb/cerberus/phase-ii/README.md). O Horizon não adota seus nomes, CLI, banco, implantação nem seus resultados como evidência de cobertura de telemetria.
- **Contrato a levar para o Horizon 001, como método:** uma fonte de referência registra IDs e tempos dos eventos esperados; o adaptador de coleta relata o que entregou; o núcleo contabiliza decisões. Repetição não vira evento novo; atraso e ausência são estados distintos, e ausência de observações não autoriza afirmar janela limpa. Trocas de adaptador não devem exigir mudanças nas regras de avaliação. Esses são requisitos do estudo, ainda não resultados de um teste.

Não há cópia de código, fusão de backlogs, dependência de execução ou implantação derivada desta decisão. Qualquer integração futura precisa de decisão de arquitetura separada e verificável.

## Ordem de trabalho

1. Manter o Horizon como registro central, com revisão, ambiente, fonte, unidade, achado e limite de cada evidência.
2. Aproveitar os contratos arquiteturais do Cerberus original no desenho do Horizon 001, deixando a Fase II independente.
3. Quando houver condições de bancada, limitar ARES ao ensaio de retorno da troca. Sem matriz nova, sem EXP-014, sem promover o adaptativo por sinal inconclusivo.

O Horizon 001 ainda não tem dados próprios. Nenhum requisito acima autoriza iniciar implementação do HADES.
