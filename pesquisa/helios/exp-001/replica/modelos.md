# Hélios 2027 | Critérios de evidência

A configuração x deve respeitar limites físicos e garantias funcionais antes da comparação de custo. Para trabalho correto W, medir W/CPU-s, W/s e, com instrumentação, W/J. Comparar sob a mesma carga e publicar os valores absolutos. Uma configuração domina outra quando não piora nenhum objetivo e melhora pelo menos um. Nenhum índice substitui a auditoria dos efeitos.

## Cerberus • EXP-001

Para cada bloco b há quatro rodadas, combinando unicidade persistente D e interrupção F. Cada rodada emite 200 eventos e 2.000 leituras locais. O consumidor interrompido conclui o commit do ID 61 e sai antes do ACK. A fila permanece no produtor. A validação exige zero ausências, zero conteúdos inesperados e zero excedentes com proteção. O controle positivo deve duplicar apenas o ID 61 sob falha.

- Recuperação = 1.000 × (empty − cut) ms. Inclui espera programada de 250 ms.
- Drenagem = 1.000 × (empty − ready) ms.
- Latência da leitura i = 1.000 × reads[i] − i ms. Para cada par, usar os índices agendados no intervalo da falha, início inclusivo e fim exclusivo. Com n ≥ 100, selecionar o posto ⌈0,95n⌉. Calcular p95 com falha menos p95 sem falha dentro do bloco e somente então obter a mediana.
- CPU incremental = CPU(D=1,F=0) − CPU(D=0,F=0) por bloco. O RSS máximo é medido separadamente por processo.
- O protocolo original exige empty < 1,99 s desde o início da carga. Se ultrapassado, o tempo até a fila esvaziar continua observável, mas inclui um período sem novas chegadas. A auditoria suplementar mantém esses tempos na descrição e omite o p95 dos pares sem janela completa. Não converte uma campanha rejeitada em aprovada.
- Hipótese futura sob carga sustentada com taxas constantes e μ > λ, tempo de drenagem ≈ fila na prontidão / (μ − λ). A fila no relançamento não mede a fila na prontidão. Para testar limitação de reentregas, fixar previamente taxa, margem de latência e prazo máximo de drenagem.

## Demais frentes | hipóteses propostas, sem validação neste ensaio

| Frente | Hipótese e métrica | Condição de validação proposta |
|---|---|---|
| Hades | Reduzir CPU por evento preservando sensibilidade VP/(VP+FN) | Economia ≥20%, perda ≤1 ponto percentual em conjunto independente e teto de falsos positivos pré-fixado |
| Polyglota | Aceleração S = tempo homogêneo / tempo híbrido | S ≥ 1,20 incluindo comunicação, saídas equivalentes |
| Hidra | Reduzir CPU-segundos por byte com memória limitada | Verificar correção e interoperabilidade em vetores de referência, medir pico sob carga longa. Segurança requer avaliação separada |
| Ruby | Menos alocações por operação reduzem tempo de coleta | Redução ≥20% de alocações, tempo de coleta menor e testes funcionais aprovados |
| Gadget | Autonomia em horas ≈ Wh úteis / potência média em W | Comparar previsão com descarga medida sob cargas distintas, fixar tolerância antes do teste |
| Ícarus | Competitividade = vazão legada / vazão moderna | ≥75% na mesma tarefa e qualidade, medindo desempenho sustentado e temperatura |
| Workshop Academy | Ganho = (pós − pré)/(máximo − pré) | Média ≥0,40 e retenção ≥70% do ganho aos 30 dias. Tratar separadamente notas iniciais máximas, ganhos não positivos e evasão |

Definir antes de cada campanha efeito mínimo, tolerâncias e tamanho amostral. Usar blocos independentes para inferência. Os eventos de uma mesma rodada compartilham a falha e não são réplicas independentes. Os limiares da tabela são metas de planejamento.
