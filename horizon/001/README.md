# Horizon 001 · Piloto de cobertura

**Pergunta:** zero alertas distingue uma janela observada sem sinais de uma janela sem dados? Avaliamos dois resultados separados: a cobertura da fonte e os sinais de fato observados.

## Método

Execute `node horizon/001/replay.mjs` na raiz do repositório. Sem dependências externas. A execução registrada abaixo usou V8. O relógio é virtual e o corte é 100 ms; não é uma meta de latência medida.

- A referência de cada cenário especifica os eventos esperados e não é passada ao avaliador. O adaptador simulado entrega eventos sequenciados e, quando disponível, um fechamento com a contagem emitida pela fonte.
- No corte, a cobertura é completa se o fechamento chegou e todas as sequências esperadas chegaram. Sem fechamento fica indeterminada; fechamento com lacuna fica incompleta. O mesmo evento repetido não conta duas vezes. O sinal marcado na amostra é um rótulo sintético, não uma ameaça detectada.
- A referência sem estado de cobertura só reporta presença ou ausência de alerta. Ela não representa um SIEM ou EDR comercial.

## Resultado · 6/6 cenários conforme o esperado

| Cenário | Cobertura no corte | Alertas | Eventos após o corte |
| --- | --- | ---: | ---: |
| Silêncio com fechamento | Completa | 0 | 0 |
| Sem eventos e sem fechamento | Indeterminada | 0 | 0 |
| Atividade benigna | Completa | 0 | 0 |
| Lacuna e sinal observado | Incompleta | 1 | 0 |
| Evento entregue tarde | Incompleta | 0 | 1 |
| Sinal entregue duas vezes | Completa | 1 | 0 |

O resultado sem cobertura foi idêntico no primeiro e no segundo cenários: zero alertas. Com cobertura explícita, o núcleo distinguiu os dois e preservou o alerta mesmo com lacuna. O replay contabilizou o evento atrasado sem alterar retroativamente a decisão no corte.

## Limites e próximo ensaio

Isto verifica o contrato em seis casos construídos, não sensibilidade, taxa de falso positivo, custo de CPU ou confiabilidade de um coletor real. A referência ainda é uma fixture, não uma medição independente na máquina; o fechamento é confiável por construção e só cobre os eventos registrados pela fonte, não o que ela própria deixou de registrar.

Próxima etapa: no N4020, registrar a emissão de eventos benignos em um log independente do adaptador; repetir a mesma sequência em repouso e sob uma carga controlada; comparar perdas e atrasos, tempo até perceber perda de cobertura e custo de observação. Fixar critérios e prazo de entrega antes da rodada de confirmação. Nenhuma mudança no HADES, no ARES, no Orion ou na Fase II do Cerberus.
