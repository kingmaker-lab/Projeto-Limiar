# EXP-CER-II-002 | O Custo da Sobrevivência

**Trilha:** CERBERUS Fase II × Projeto Limiar. **Estado:** bancada implementada; medição no Intel N4020 pendente.

## Hipótese H2, pré-registrada

Sob algumas cargas e tamanhos de SQLite, uma cadência adaptativa de snapshot poderá produzir menos trabalho de preservação que uma cadência fixa **sem violar o orçamento declarado de RPO**. Uma vitória por velocidade sem recuperação ou com interferência excessiva não confirma a hipótese.

Não presumimos que a estratégia adaptativa será melhor; resultados negativos são publicáveis.

## Desenho experimental

| Variável | Níveis e procedimento |
| --- | --- |
| Tamanho | 1, 8, 32 MiB com tabela sintética de SQLite zeroblob |
| Alterações | Aplicações reais autenticadas de política pelo AEGIS/ATLAS |
| Controle | Sem snapshots adicionais (não recuperável após perda de DB) |
| Fixo | 5, 15, 60 minutos **virtuais**, 1 revisão = 60 segundos virtuais por padrão |
| Por revisões | Checkpoint a cada 5 ou 10 alterações |
| Adaptativo | Último custo observado de backup × custo **assumido** de refazer revisão, limitado por 8 alterações e 15 min virtuais |
| Retenção | Máximo três checkpoints por ensaio, incluindo geração inicial 0 |
| Falha | Serviço encerrado, arquivo ativo excluído após a última aplicação e checkpoint devido |
| RTO proxy | Verificação, cópia restaurada em caminho novo, leitura do estado, primeiro PING/PONG real em TCP loopback |
| Controles | Diretório temporário isolado por ensaio; ordem de políticas embaralhada por seed |
| Ambientes | Linux CI para funcionalidade; Debian 13 / Celeron N4020 para custo real |

**Critérios funcionais:** todas as cópias recuperadas precisam ter integridade comprovada e geração correspondente ao último checkpoint. A condição de RPO considerada aceitável para esta bancada é **até 8 revisões e 15 minutos virtuais**. O controle sem snapshots não tem RPO/RTO igual a zero; ambos são ausentes e deve constar como não recuperável.

## Métricas do relatório

- Snapshot: tempo de parede, CPU processual, bytes gerados e bytes retidos.
- Recurso: bytes escritos informados por /proc/self/io e maior **amostra** de RSS em /proc/self/status. Nenhum dos dois é uma medida direta de energia, escrita física em NAND ou verdadeiro pico de RAM.
- Serviço: tempo p95 de aplicação, latências de admissão + PING/PONG em loopback e quantidade de falhas de observação.
- Amostras de serviço: só apresentar p95 com pelo menos 20 pontos e p99 com 100; caso contrário, campo null.
- Falha: RPO em revisões, RPO em segundos **virtuais** e RTO proxy em milissegundos.

**Limites:** os intervalos fixos usam uma linha do tempo simulada, não exigem esperar minutos. O RTO proxy não inclui reboot de SO, reparo de dispositivo, serviços externos ou operador. O monitor está no mesmo processo e seu custo aparece na CPU medida. O zeroblob ocupa páginas SQLite reais, mas não representa uma aplicação com dados do mundo real. Nenhum dado sensível ou endpoint externo é utilizado.

### Adaptação sem promessas implícitas

A política adaptativa cria snapshot quando a idade virtual chega a 15 minutos OU há 8 revisões pendentes. Antes dos limites, se passaram 2 minutos, antecipa a cópia caso o produto alterações_pendentes × custo_assumido_de_reconstrução_por_revisão atinja o custo real observado do snapshot anterior. Valor inicial do custo assumido: **5 ms/revisão**, parâmetro de cenário, **não medição no N4020** e nem modelo treinado.

## Reprodução

Da pasta cerberus/phase-ii, com Python 3.13 e sem dependências externas:

Smoke CI (1 MiB, 12 revisões, 1 repetição):

    python3 -m unittest discover -s tests -v
    python3 -m cerberus.exp002 --profile smoke --output-dir ./results-smoke-local-001

Piloto (1, 8 e 32 MiB, 24 revisões, 3 repetições):

    python3 -m cerberus.exp002 --profile pilot --output-dir ./results-pilot-001

Campanha N4020 (1, 8, 32 MiB; 60 revisões; 30 repetições por política/tamanho):

    python3 -m cerberus.exp002 --profile full --output-dir ./results-n4020-001

**Aviso:** full = 630 ensaios, muitos snapshots, possível escrita de dezenas de GiB e aquecimento de hardware; execute apenas com espaço, temperatura e carga sob controle. Não rode como monitoramento automático nem durante tarefas críticas. Primeiro smoke e piloto.

Personalização (sempre usar diretório de saída que ainda não existe):

    python3 -m cerberus.exp002 --profile smoke --sizes 1,8 --steps 20 --repetitions 5 --seed 2301 --policies baseline,fixed-5m,revisions-5,adaptive --output-dir ./results-local-001

Flags --assumed-rebuild-ms-per-revision e --probe-interval-ms controlam respectivamente o cenário da política adaptativa e a frequência de sondagem do TCP.

Arquivos criados: results.json (observações e ambiente) e trials.csv (linhas por braço e repetição), com cabeçalhos e schema_version 1.

### Interpretação pareada e não causal

Depois de obter resultados de uma campanha:

    python3 -m cerberus.exp002_analysis ./results-pilot-001/results.json --output-dir ./analysis-pilot-001

O analisador gera analysis.json, summary.csv e contrasts.csv. Agrupa políticas por tamanho físico e emparelha revisões somente pela mesma repetição. Relata medianas e diferenças adaptativa versus fixed-5m, inclusive o aumento ou redução do RPO. Só calcula intervalo bootstrap percentil de 95% quando existem pelo menos 10 pares úteis; amostras menores retornam null. O bootstrap é descritivo e não corrige interferência por temperatura, carga externa ou falhas de aleatorização.

Antes de emitir tabelas, o analisador verifica a matriz declarada de tamanhos, políticas e repetições. Um ensaio ausente, duplicado ou fora do desenho interrompe a análise, sem alterar o arquivo de origem. Cada linha deve repetir a seed, as revisões e o passo virtual do desenho. Preserve coletas incompletas como tal; não preencha a matriz com zeros.

Para cada recuperação observada, o analisador recalcula o RPO pela diferença entre a geração final e a do último snapshot recuperado, e confere o orçamento de 8 revisões **e** 900 s virtuais. Uma recuperação que não ocorreu mantém RPO/RTO ausentes e não atende ao orçamento. Os contrastes reportam separadamente o atendimento ao orçamento da política comparada e do comparador. A verificação confere a consistência do relatório, não reabre o SQLite nem certifica recuperação operacional.

O baseline sem backup continua com RPO/RTO ausentes. Comparações de CPU/tempo são proxies técnicos, não um custo monetário ou uma prova de causalidade. A saída contém CPU, arquitetura, versões Python e SQLite. Não misturar CI com hardware-alvo; nenhum valor de CI estabelece RTO ou overhead do N4020.

## Critérios de interpretação

Uma política pode ser excluída se não satisfizer integridade ou RPO. Para avaliar interferência na admissão, é obrigatório primeiro observar o baseline do piloto e **registrar o limite tolerável de p95 antes** da campanha confirmatória. Teste sem amostras suficientes deixa percentis como null.

Ponto de equilíbrio econômico, para período explicitado:

    custo_de_protecao < probabilidade_de_falha × dano_evitado

A campanha mede proxies técnicos, não converte custos de CPU, armazenamento e recomputação em valores monetários e não estima a probabilidade de falha. Esses parâmetros precisam ser obtidos por análise independente. Uma comparação com intervalos de confiança e distribuição de diferenças pareadas requer a campanha no N4020.

## Próximos passos

1. CI verde, revisar instrumentação e resultados smoke sem interpretá-los como evidência de vantagem.
2. Piloto controlado no N4020, com monitoramento externo de temperatura, estado de energia, espaço livre e ruído do sistema.
3. Estabelecer limiares de interferência, depois executar replicações em blocos randomizados.
4. Publicar JSON/CSV, hashes, resumo descritivo, diferenças e incerteza. Reportar resultados negativos.

A execução atual não altera o Worker CERBERUS nem o serviço de produção; ela opera somente com bases descartáveis, sem conectar serviços externos.
