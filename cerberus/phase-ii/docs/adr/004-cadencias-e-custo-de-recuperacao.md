# ADR 004 · Avaliar cadências de backup contra perda e custo

**Status:** decisão experimental, não política de produção.

## Contexto

O snapshot autenticado da Fase II permite recuperar SQLite perdido. A cadência tem custo: I/O, CPU, armazenamento e interferência sobre o serviço TCP. Não sabemos qual regra é preferível sob restrições do Celeron N4020.

## Alternativas

1. Comparar somente tempo de sqlite3.backup: ignora hash, autenticação, retenção, recuperação e impacto no consumidor.
2. Agendar snapshots diretamente dentro de AEGIS/ATLAS/PHOENIX: altera operacionalmente o protocolo antes de medir.
3. Runner descartável e independente que reutiliza o código de aplicações de revisões e snapshots da Fase II, com controle sem backups e seis estratégias protegidas.

## Decisão

Adotar a alternativa 3 e comparar: baseline; periodicidade fixa de 5/15/60 minutos virtuais; revisão a cada 5/10 mudanças; estratégia adaptativa com custo observado do último checkpoint e valor assumido de recomputação por revisão. Todas as estratégias recuperáveis iniciam com checkpoint na geração zero e retêm até 3 snapshots.

O runner usa banco SQLite de verdade, política autenticada e sondagem do consumidor TCP em 127.0.0.1. O arquivo ativo é excluído após encerrar o serviço, dentro de diretório temporário. Não usa operadores, chaves ou arquivos reais.

## Hipótese e critérios

Hipótese: a estratégia adaptativa pode reduzir esforço sem exceder 8 gerações ou 15 minutos virtuais de perda. A hipótese pode ser rejeitada. Nenhum RPO de relógio real deriva de intervalos virtuais. O RTO é proxy técnico local, não garantia de produção.

Sem amostra suficiente não calculamos p95 (mínimo 20) ou p99 (mínimo 100). Critérios de degradação de latência serão fixados com base no piloto, antes de experimentos confirmatórios. Um benchmark do CI não caracteriza o N4020.

## Consequências

Há nova instrumentação e um workflow de testes, sem modificação no serviço existente ou Worker público. Uma escolha operacional exigirá campanha reproduzível no hardware alvo, orçamento de perda/latência e análise de incerteza. O valor de recomputação de 5 ms/revisão é suposição de cenário e precisa ser testado por sensibilidade.
