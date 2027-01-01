# Hélios · abertura oficial 2027 e desenho do EXP-002

**Data:** 01/01/2027 (Brasília). **Estado:** pesquisa ativa; desenho de piloto, sem coleta nova e sem conclusão confirmatória. O Projeto Limiar é o destino de toda nova evidência. O Cerberus original do Workshop permanece intacto e referenciado como antecessor; Cerberus Fase II é uma linha complementar de recuperação de estado, não uma renomeação do original nem do Hélios EXP-001.

## Pergunta

Quanto custa manter um serviço independente útil enquanto outro falha e se recupera, preservando a consistência? O próximo ensaio compara estratégias de drenagem da fila após uma interrupção controlada, em vez de confundir rapidez de recuperação com integridade.

## Base verificada

- [Cerberus original, Lab 03](https://github.com/kingmaker-lab/The-Workshop./blob/2ae931439cfa83deec6c3260e2a23465524351ab/Cerberus/experiments/03-delivery-boundaries/README.md): duas entregas e uma notificação persistida com outbox SQLite + HTTP local e consumidor idempotente. Não é garantia distribuída de exactly-once.
- [Hélios EXP-001](../exp-001/README.md) e [réplicas](../exp-001/replica/README.md): no N4020, 48 rodadas, 9.600 eventos e 96.000 consultas; 12 duplicações sem proteção, zero com proteção, nenhuma perda. Duas falhas excederam 1,99 s; efeito de p95 inconclusivo. O lote de eventos de uma rodada não equivale a réplicas independentes.
- [Cerberus Fase II, smoke](../../cerberus/2026-12-31-smoke/README.md): 47 testes; 6/7 políticas recuperaram, controle sem snapshot não recuperou. EPYC, 1 MiB, 8 revisões, uma repetição. Não é medida de recuperação ou de custo no N4020.

## Hipótese de trabalho

Limitar a taxa nominal de despacho após prontidão do novo consumidor pode reduzir a interferência nas leituras independentes (p95) em troca de drenagem mais longa. A alternativa sem limite pode ser melhor: o teste admite regressão, empate e resultado inconclusivo.

Quando a chegada sustentada é λ e a vazão efetiva de ACKs é μ, sob taxas estáveis e μ > λ, espera-se aproximadamente T = Q_ready / (μ − λ) para a drenagem; a fila na prontidão precisa ser medida, e não inferida a partir da fila no relançamento. Se μ ≤ λ, não há garantia de drenagem enquanto novas chegadas continuam. Essa relação é uma hipótese simplificada, não uma medida.

## Piloto local, exclusivamente sintético

1. Preservar o comparador de EXP-001: produtor com FIFO em RAM, consumidor separado com SQLite WAL e efeito idempotente por ID, leituras independentes, interrupção do consumidor após commit e antes do ACK. Não modificar o histórico.
2. Manter carga nominal de 100 eventos/s e 1.000 leituras/s, janela suficientemente longa para observar chegadas **durante** a recuperação. Comparar despacho pós-prontidão sem limite, teto nominal de 150 e de 200 tentativas/s; registrar a taxa efetiva de ACKs e a fila. Teto nominal não é taxa de ACK garantida. Em cada bloco, executar controle sem falha e falha para cada política; manter proteção idêntica. Controle positivo sem proteção separado, somente para verificar a instrumentação. Ordem randomizada por seed registrada e braços pareados por bloco.
3. Verificar antes de comparar: zero efeitos ausentes, inesperados ou excedentes nos braços protegidos; identificar exatamente as reentregas. Medir Q_ready, vazão de ACKs, tempo interrupção→prontidão e prontidão→fila vazia sob novas chegadas; se houver censura por final de carga, registrar como censurada. Medir p95 das leituras em janelas de índices agendados equivalentes, com n ≥ 100; CPU de produtor e filhos, RSS por papel e bytes locais. Não somar máximos de RSS em instantes distintos.
4. Começar com smoke funcional em cloud, depois piloto N4020 somente se disponível, ocioso e supervisionado. Manter gate térmico do EXP-001: início ≤ 79°C, interrupção se amostra ≥ 85°C; sensor disponível obrigatório no hardware-alvo. Sem campanha automática durante uso do notebook. Preservar todas as coletas, inclusive abortos, falhas e resultados negativos. Cloud não substitui N4020.
5. Antes da campanha confirmatória, congelar duração, margem mínima relevante de p95, máximo de drenagem aceitável e quantidade de blocos com base no piloto, sem usar dados confirmatórios para alterá-los. Ausência de duplicatas não prova vantagem de latência. Uma escolha exige integridade, margem de latência, prazo de recuperação e custo explicitamente reportados. Sem margem congelada, réplicas suficientes ou sensor válido, o resultado permanece exploratório.

**Saída:** JSONL bruto por rodada, metadados de ambiente/seed, análise pareada por bloco, hashes e relatório com limitações. Diferenciar RTO local de tempo de restabelecimento de infraestruturas reais. Falha do produtor, perda de energia, efeitos externos, concorrência distribuída e segurança de produção ficam fora. Nenhuma execução, deploy ou alteração em Workshop/Wolfpack foi realizada por este documento.
