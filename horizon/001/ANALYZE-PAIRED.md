# Horizon 001 — analisar pares sem executar carga

O analisador lê resultados agregados já obtidos e não acessa sensores, rede, processos ou estado do host. Não gera nem comprova carga por conta própria. As regras do [plano prospectivo](PAIRED-PILOT.md) e a validação do coletor continuam sendo pré-requisitos do ensaio.

```sh
python3 -B horizon/001/analyze_paired.py --self-test
python3 -B horizon/001/analyze_paired.py horizon/001/examples/paired-synthetic.json
```

## Entrada e critérios

O JSON usa `schema: "horizon-001-paired-v1"`, um booleano `synthetic`, a ordem planejada em `schedule` e todos os registros de blocos em `blocks`. Para resultados físicos, fixe o arquivo de ordem antes de coletar e marque `synthetic: false`; são exigidos 30 pares, 15 de cada ordem. Esse rótulo é uma declaração de procedência, não sua verificação.

- Cada linha planejada tem `pair` (ID como `P01`) e `order` (`AB` ou `BA`). Em cada bloco, registre `pair`, `condition`, `position` (1 ou 2, em ordem de execução) e `status` (`complete` ou `aborted`). Não adicione um novo par para substituir outro.
- Para um bloco completo, informe `load_induced`, os contadores `on_time`, `late`, `missing`, `emitted_after_cutoff`, `duplicates` e `coverage_at_cutoff` (`complete`, `incomplete` ou `unknown`). Os três primeiros contadores precisam somar 24. Atraso de emissão é contado em separado: é um subconjunto de `late + missing`, não um evento adicional. O corte não é recalculado pelo analisador.
- Em B, informe `load_wall_ns` e `load_cpu_ns` da tarefa de carga medida independentemente. A carga só é elegível se a duração cobrir ao menos 2 s e a razão CPU/tempo estiver no intervalo inclusivo de 0,35 a 0,65. Em A, marque `load_induced: false`; isso não significa ausência de atividade de fundo.
- Os campos `median_us`, `max_us` e `worker_cpu_ms` são secundários e podem faltar. Valor ausente não vira zero. Guarde CPU da máquina e dados de guarda térmica separadamente, sem inserir detalhes privados do host no JSON.
- Uma interrupção tem `status: "aborted"` e motivo curto: `thermal_limit`, `sensor_unavailable`, `worker_failure`, `operator_stop`, `preflight_failure`, `load_unverified` ou `other`. Não inclua controles de silêncio nesse arquivo de janelas com tráfego. Relate esses controles à parte, como determina o plano.

## Saída

Há uma linha para cada par planejado, inclusive os sem registros. Um par só entra na comparação quando há exatamente um registro válido de cada condição, na ordem planejada. Se houver duplicatas, todos os registros do slot aparecem, sem escolher o que favorece a análise. Eventos jamais entregues até o fim da coleta ficam separados dos que chegaram após o corte. O desfecho primário é `B_minus_A_summary.not_on_time`, calculado por par a partir de `late + missing`. Valores positivos significam mais eventos fora do prazo em B. Mediana, mínimo e máximo são descritivos, com seu próprio denominador de pares; não demonstram equivalência. Input estruturalmente inválido sai com código 2; uma execução válida com pares excluídos produz relatório e não é confundida com erro de leitura.

A amostra **sintética** tem quatro pares planejados e oito registros: um par elegível, um interrompido, um com carga não comprovada e um duplicado. Só o primeiro contribui para o desfecho (B−A = +2 marcadores fora do corte).
