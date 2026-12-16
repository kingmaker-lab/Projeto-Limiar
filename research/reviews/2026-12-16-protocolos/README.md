# Resultados dos protocolos — 16/12/2026

Este inventário cruza os índices dos repositórios ativos com as 71 entradas do [Atlas Orbital fixado](https://github.com/kingmaker-lab/The-Arsenal-/blob/0f6c8abd09867884b2ee26743eecc21ec014d517/apps/atlas-orbital/src/catalog.json). Um cartão pode ser um protocolo, um produto, um repositório guarda-chuva ou uma ferramenta da Operação Poliglota: **71 entradas não são 71 benchmarks**. Nenhuma medição desta revisão usou o notebook ou o tablet do Gabriel, nem produziu alteração em serviço de produção.

- **Nova bancada:** execução nesta rodada em nuvem descartável, ambiente registrado.
- **Histórico e reanálise:** evidência anterior, com a fonte ligada; recalcular arquivo não equivale a repetir coleta física.
- **Teste funcional / CI:** confirma um comportamento sob o teste, não desempenho ou eficácia real.
- **Sem medição localizada:** nada verificável nas fontes consultadas; não implica que não existe nenhum resultado.

## Resultados por frente

| Frente | Classe de evidência | Resultado e limite |
|---|---|---|
| Ícarus | Bancada histórica, sintética | 30 sementes, 46.080 linhas sintéticas, 4 de 5 metas. Perda de 1,289 pp não atingiu a meta de 1 pp; CPU +9,88% contra FULL nativo. Arquivo bruto não encontrado nesta revisão. [Fonte](https://github.com/kingmaker-lab/The-Workshop./blob/7f1c69d5e83efbff248a72f11cffd494765d12ff/research/limiar/icarus/scientific/CYCLE-I.md) |
| Athena | Pilotos sintéticos | Quatro pilotos, 680.960 linhas e 138.560 avaliações (não independentes); nenhuma violação de prefixo reportada. Não é verificação formal. [Fonte](https://github.com/kingmaker-lab/The-Workshop./blob/7f1c69d5e83efbff248a72f11cffd494765d12ff/research/limiar/icarus/scientific/ATHENA-RESULTS.md) |
| Gauss | Bancada histórica, sintética | 120 sementes em cinco blocos, 3.360 cronometragens nativas; CAUSAL usou 61,14% menos CPU de kernel com perda de 0,824 pp. Não mede ponta a ponta. [Fonte](https://github.com/kingmaker-lab/The-Workshop./blob/7f1c69d5e83efbff248a72f11cffd494765d12ff/research/limiar/icarus/scientific/ATHENA-RESULTS.md#gauss--prospective-synthetic-confirmation) |
| Atlas / Ícarus | Piloto com dados públicos de movimento | Motion: 9 participantes retidos e 2.947 janelas, −54,31% de CPU nativa e −9,739 pp de qualidade na cota de 25%. Kinesis: 21 participantes de treino, −40,20% de CPU no melhor BENEFIT testado; não bateu a meta conjunta. [Fonte](https://github.com/kingmaker-lab/The-Workshop./blob/7f1c69d5e83efbff248a72f11cffd494765d12ff/research/limiar/icarus/scientific/ATHENA-RESULTS.md#atlas-01-motion--first-real-signal-pilot) |
| Omega | Piloto com dados públicos de movimento; reanálise | 8 participantes retidos, 3.640 janelas, 18.620 chamadas cronometradas. Kernel −55,77% de CPU (agregação geométrica), tempo nativo completo +2,66%, perda macro publicada 2,9293 pp. Benefício parcial, não replicação em outro hardware. [Fonte](https://github.com/kingmaker-lab/The-Workshop./blob/7f1c69d5e83efbff248a72f11cffd494765d12ff/research/limiar/icarus/scientific/OMEGA-RESULTS.md) |
| Prometheus | Bancada física histórica; resultado negativo reanalisado | 960 execuções pareadas + 576 fatoriais. O equilíbrio interpolado de 157,44 KiB não se repetiu. Sem atribuição causal a cópia de páginas ou limitação térmica. [Fonte](https://github.com/kingmaker-lab/Projeto-Limiar/pull/45) |
| Horizon | Piloto físico sem carga induzida; sob carga, não medido | Três janelas no N4020, 72/72 marcadores no prazo. Três fechamentos silenciosos explícitos; três ausentes permanecem desconhecidos. Os 30 pares AB/BA são planejamento, não resultados. [Fonte](https://github.com/kingmaker-lab/Projeto-Limiar/blob/ba6f85aec3582c995520e0adf4c1aa7e4ffe59c0/horizon/001/evidence/n4020-2026-12-14.json) |
| Ouroboros II | Modelo sintético por chave | Oito chaves; 65.536 blocos por célula. Nove rodadas foi o menor valor entre 8, 9 e 12 que passou os cortes avaliados. Não é prova de equivalência ou segurança. [Fonte](https://github.com/kingmaker-lab/Projeto-Limiar/blob/ba6f85aec3582c995520e0adf4c1aa7e4ffe59c0/ouroboros/phase2/README.md) |
| Hidra | Prova de uma rodada e novo controle exato | 6.500 entradas produto e 4.112 inversões pequenas, sem divergência. Não reproduz o conjunto histórico de 1.024, não cobre multi-rodada ou 16 bits, nem mede hardware quântico. [Fonte](https://github.com/kingmaker-lab/Projeto-Limiar/pull/45) |
| Cerberus II / Aegis–Atlas–Phoenix | Bancada funcional; recuperação local | 10 verificações funcionais registradas, incluindo confirmação/rejeição concorrente e rollback sob interrupção. Orçamento de RPO utiliza revisões e segundos virtuais; RTO é local/loopback, sem medição operacional. [Fonte](https://github.com/kingmaker-lab/Projeto-Limiar/blob/ba6f85aec3582c995520e0adf4c1aa7e4ffe59c0/cerberus/phase-ii/docs/verification.md) |
| Hermes / Mercurius | Bancada histórica no N4020; reanálise de JSON | 3 × 1.000 documentos sintéticos, zero divergência contra Go. 641–1.737 documentos/s, p95 1,168–9,096 ms. Não é SAP/HANA ou tráfego fiscal real. [Fonte](https://github.com/kingmaker-lab/Projeto-Limiar/blob/ba6f85aec3582c995520e0adf4c1aa7e4ffe59c0/hermes/mercurius/results/batch-2301.md) |
| Janus / Logos | Teste funcional de compatibilidade | 10/10 decodificações UTF-8 exatas em dois testes isolados do legado HEART_003. Não mede tokenizador defensivo, F1, latência, RAM ou adoção; outras trilhas sem medição localizada. [Fonte](https://github.com/kingmaker-lab/Projeto-Limiar/blob/ba6f85aec3582c995520e0adf4c1aa7e4ffe59c0/janus/logos/AUDITORIA-ARGUS-V04.md) |
| ARES / Centurião | Bancada N4020 histórica; negativo reanalisado | EXP-015: 144 lotes, 7.296 respostas e 3.280/3.280 descritores. Trocar epoll por pool ficou 67,50 e 64,54 ms atrás do modo fixo; no R2, custo adaptativo +1,70% em C3 e +4,23% em C4, 10 sementes por cenário. Em [ARES HTTP](https://github.com/kingmaker-lab/The-Workshop./blob/b404876bbc5fc1cfabefa0526b04a6a32a2c8738/ares/http-server/README.md), 33/33 testes de loopback, não produção. [Fonte](https://github.com/kingmaker-lab/The-Workshop./blob/b404876bbc5fc1cfabefa0526b04a6a32a2c8738/ares/research/exp015/evidence/n4020-20261210.csv) |
| Cerberus original | Bancada histórica, simulada | Perda de confirmação simulada: 2 tentativas, 1 efeito persistido, SQLite e HTTP local. Não demonstra exatamente uma vez em geral. [Fonte](https://github.com/kingmaker-lab/The-Workshop./blob/b404876bbc5fc1cfabefa0526b04a6a32a2c8738/Cerberus/experiments/03-delivery-boundaries/README.md) |
| Ouroboros Low Level | Modelo histórico, truncado | Na mesma entrada de 32 bits, Floyd 610.539 vs Brent 402.307 avaliações. Não mede robustez de SHA-256 ou segurança. [Fonte](https://github.com/kingmaker-lab/The-Workshop./blob/b404876bbc5fc1cfabefa0526b04a6a32a2c8738/research/cryptography/ouroboros-low-level/README.md) |
| WOLF-VM | Teste funcional | 17 testes locais v0.1; a vitrine não executa o interpretador e não há benchmark público localizado. [Fonte](https://github.com/kingmaker-lab/The-Workshop./blob/b404876bbc5fc1cfabefa0526b04a6a32a2c8738/wolf-vm/README.md) |
| Crypto Lab | Teste de simulador | 15 verificações do protocolo e 10 de interface na prévia HTTPS. Não é uma implantação criptográfica. [Fonte](https://github.com/kingmaker-lab/The-Workshop./blob/b404876bbc5fc1cfabefa0526b04a6a32a2c8738/web/crypto-lab/signatures/README.md) |
| Argus | CI funcional com fixture | 49 testes documentados e CI verde; sem acurácia, taxa de falsos positivos ou desempenho em campo. [Fonte](https://github.com/kingmaker-lab/The-Workshop./actions/runs/45387286610) |
| Raven / WolfHunter | Sem medição localizada | Há regras, demonstrações e instruções de teste; sem benchmark/eficácia auditável nesta revisão. [Fonte](https://github.com/kingmaker-lab/The-Workshop./blob/b404876bbc5fc1cfabefa0526b04a6a32a2c8738/raven/README.md) |
| Atlas Genesis | Bancada física em PR aberto | N4020, Go 1.24.4, três auditorias em memória de 1.024 blocos/1.023 assinaturas: média de 250 ms e 5,54 MB de alocações acumuladas. Exclui disco; não é RSS nem consenso distribuído. [Fonte](https://github.com/kingmaker-lab/Projeto-Limiar/blob/36c5102ecbf14a2140db06930573ac048f3ea08d/atlas/RESULTADOS.md) |
| Daedalus Genesis | Bancada física em PR aberto | N4020, sessão de 75 s com 16 agentes locais e 8 consumidores SSE em loopback: 597 mensagens de atividade, 36 snapshots por cliente e nenhum HTTP 503. JVM: 105,60 MiB RSS de pico observado. Não mede navegador ou rede remota. [Fonte](https://github.com/kingmaker-lab/Projeto-Limiar/blob/3964d18d3134fc2a0b39f9192fa048cc140024a8/daedalus/README.md) |
| SAPW | Sem medição independente localizada | A entrada do Atlas não traz evidência própria auditável; medições agregadas do Prometheus não validam o SAPW isoladamente. [Fonte](https://github.com/kingmaker-lab/The-Arsenal-/blob/0f6c8abd09867884b2ee26743eecc21ec014d517/apps/atlas-orbital/src/catalog.json) |
| HeartAI | Nova execução em nuvem e bancada histórica | Em duas séries Linux EPYC, 21 amostras por comprimento em cada ordem: mediana com 64 tokens de 15,98 a 17,13 ms, contra 3,19 a 3,41 ms com 16. O peso do modelo não está na memória medida. No N4020 histórico, mediana de 68,21 ms com 64 tokens. Sem comparação causal entre máquinas. [Fonte](./heart006-epyc.md) |
| Protocolo Ruby | Teste funcional de CLI | 20/20 verificações sintéticas com Ruby 3.3.8. Sem throughput ou classificação de arquivo malicioso. [Fonte](https://github.com/kingmaker-lab/The-Workshop./pull/78) |
| Orion / Mintaka | Bancada histórica no N4020 | Três pares: primeira saída mediana 4,210 s fria e 1,567 s quente. Não mede latência universal; custos do motor e da entrega não estão isolados. [Fonte](https://github.com/kingmaker-lab/The-Workshop./blob/b404876bbc5fc1cfabefa0526b04a6a32a2c8738/Ruby/Ruby-Orion/web/runtime/STARTUP-BENCHMARK-N4020.md) |
| PULSE News Hub | CI e reanálise de fixture | 12 testes Linux. Rechecadas 7/7 linhas: 2 recentes, 1 atrasada, 3 sem horário confiável, 1 indisponível; alterar os cortes pode trocar linhas sem alterar o número total por estado. Não é frescor real de provedores. [Fonte](https://github.com/kingmaker-lab/Projeto-Limiar/pull/42) |
| PULSE Genesis / Mobile (runner C17) | Nova bancada Linux, nuvem EPYC | 24/24 pares válidos: 155,751 ms com um executor e 84,300 ms com dois nas medianas por modo. Razão pareada mediana 0,538929 (46,1% menos tempo); checksum igual e workspace 2→4 MiB. Sem Android/ARM/N4020 ou RSS. [Fonte](https://github.com/kingmaker-lab/Projeto-Limiar/pull/46) |
| Android AAB / Termux | Teste funcional em Linux | 4 testes de certificados descartáveis; 8 testes de preflight. Nenhuma ferramenta do Termux é executada pelo preflight; sem teste do app em Android físico ou emulador. [Fonte](https://github.com/kingmaker-lab/Projeto-Limiar/pull/43) |
| The Arsenal / Portal / Labs | CI funcional | 33/33 testes Node da raiz, incluindo núcleo e laboratórios. Portal sem interface executável certificada na principal; sem benchmark. [Fonte](https://github.com/kingmaker-lab/The-Arsenal-/pull/34) |
| Arsenal Steward | VM Debian 13.8 / X11, polkit real | Ao cancelar, zero execuções; ao autorizar, uma limpeza; 5/5 caminhos removidos na desinstalação. Sem Wayland/refresh-index; ZIP entregue, release formal pendente. [Fonte](https://github.com/kingmaker-lab/The-Arsenal-/pull/34) |
| Password Forge | Rascunho, teste funcional reportado | 6/6 verificações de política, PR não integrado; sem revisão criptográfica final ou medida operacional. [Fonte](https://github.com/kingmaker-lab/The-Arsenal-/pull/8) |
| Threat Watch | Rascunho, sem medição localizada | Sem validação ponta a ponta de login nem eficácia operacional demonstrada. [Fonte](https://github.com/kingmaker-lab/The-Arsenal-/pull/4) |
| Arsenal Mobile | Rascunho, sem medição localizada | Sem execução em aparelho físico confirmada; não confundir com a checagem Linux do Termux. [Fonte](https://github.com/kingmaker-lab/The-Arsenal-/pull/13) |
| NEXUS-06 | Bancada histórica sintética; resultado negativo | 16 sementes + 16 de réplica no atraso de 24 passos; IC 95% da diferença de F1 da GRU com objetivo focado incluiu zero nas duas baterias. Não mede telemetria real. [Fonte](https://github.com/kingmaker-lab/The-Arsenal-/blob/0f6c8abd09867884b2ee26743eecc21ec014d517/packages/neural-core/experiments/README_EXP012.md) |
| Mirror | Controle Linux local e fixture | Uma abertura e uma leitura via inotify, score 5,659523. Na fixture separada os registros elegíveis foram de 1/6 para 3/6. Não prova intrusão. [Fonte](https://github.com/kingmaker-lab/Protocolo-Mirror/pull/3) |
| HADES | CI defensivo offline e sintético | 32 testes e 448 combinações sintéticas. Sem coleta de rede ou medida de latência e eficácia em campo. [Fonte](https://github.com/kingmaker-lab/Protocolo-Hades/pull/1) |
| SHROUD | Bancada local sintética | Uma amostra sem root: 500 ciclos × 258 entradas; retenção→streaming levou 244,28→202,02 ms e 21.257→3.081 KiB de delta de heap vivo. Não é RSS nem diagnóstico físico. [Fonte](https://github.com/kingmaker-lab/SHROUD/blob/760aab922abab859ec06696576526d5f0ed4d79e/README.md) |
| NOVUM | Teste de fluxo local | Chromium 156 em loopback, uma duplicação passou de duas para uma reserva, cinco testes Node e build. Sem persistência ou deploy. [Fonte](https://github.com/kingmaker-lab/NOVUM/pull/1) |
| RPG Table 2 / Arcane Table | Teste local de build/empacotamento | Validados build, check e preservação da configuração local. Um mestre + oito jogadores é limite de desenho, não ensaio de concorrência. [Fonte](https://github.com/kingmaker-lab/RPG_TABLE_2/pull/3) |
| Atlas Orbital | Auditoria de catálogo e CI funcional | 71 IDs únicos, 5 grupos, 4 campos live declarados. Cinco regressões do catálogo e build; metadado não é disponibilidade e não mede FPS. [Fonte](https://github.com/kingmaker-lab/The-Arsenal-/blob/0f6c8abd09867884b2ee26743eecc21ec014d517/apps/atlas-orbital/src/catalog.json) |
| RPG Table legado / Network Scan Simple / Grupo AMO | Sem medição localizada | São entradas distintas no catálogo. Para Grupo AMO há protótipo visual e plano de teste; não foi certificado deploy. Network Scan foi inventariado sem rodar sondagem. [Fonte](https://github.com/kingmaker-lab/The-Arsenal-/blob/0f6c8abd09867884b2ee26743eecc21ec014d517/apps/atlas-orbital/src/catalog.json) |
| Hélios | Aguardando missão de janeiro | Sem medição atribuída ao Hélios. Cerberus original e Cerberus II são antecedentes, não resultados do sucessor. [Fonte](https://github.com/kingmaker-lab/Projeto-Limiar/pull/45) |
| Financial Hub / Cofre da Alcateia | Sem medição localizada | A revisão encontrou as entradas de catálogo, não uma série com data, carga e métrica verificáveis. Não inferir disponibilidade ou resultados financeiros. [Fonte](https://github.com/kingmaker-lab/The-Arsenal-/blob/0f6c8abd09867884b2ee26743eecc21ec014d517/apps/atlas-orbital/src/catalog.json) |
| Operação Poliglota | CI funcional de PR aberto / medições parciais | 25 ferramentas, 27 jobs verdes (25 por ferramenta e 2 transversais). Sete cargas sintéticas têm artefato de benchmark, não uma distribuição para as 25. Kotlin: 2 testes JUnit e build SDK 35; sem Android em execução. [Fonte](https://github.com/kingmaker-lab/Projeto-Limiar/blob/0d9d0598163df7e0e59834017191bf5e49380b7c/polyglot/VERIFICACAO.md) |
| Active Sensing / VOI | Sem medição localizada | Proposta catalogada, sem resultado verificado de detecção, custo ou latência. [Fonte](https://github.com/kingmaker-lab/The-Workshop./blob/b404876bbc5fc1cfabefa0526b04a6a32a2c8738/science/catalog.json) |

## Cobertura do catálogo

Para cada entrada, a coluna indica a linha correspondente acima ou a ausência de resultado independente. As 25 ferramentas Poliglota pertencem ao mesmo [PR aberto](https://github.com/kingmaker-lab/Projeto-Limiar/pull/7), com [27 jobs verificados](https://github.com/kingmaker-lab/Projeto-Limiar/actions/runs/46474756823); os exemplos abaixo são os controles ou medições pontuais descritos no [ledger](https://github.com/kingmaker-lab/Projeto-Limiar/blob/0d9d0598163df7e0e59834017191bf5e49380b7c/polyglot/VERIFICACAO.md), não 25 benchmarks comparáveis.

| ID | Frente do Atlas | Evidência ou limite |
|---:|---|---|
| 1 | Ícarus | Ícarus |
| 2 | Cerberus II | Cerberus II |
| 3 | Ouroboros II | Ouroboros II |
| 4 | Hermes | Hermes / Mercurius |
| 5 | Janus | Janus / Logos |
| 6 | Prometheus | Prometheus |
| 7 | Projeto Limiar | Guarda-chuva Limiar, não é experimento |
| 8 | Athena | Athena |
| 9 | Gauss | Gauss |
| 10 | Atlas · Ícarus | Atlas / Ícarus |
| 11 | Omega | Omega |
| 12 | Horizon | Horizon |
| 13 | Atlas Genesis | Atlas Genesis |
| 14 | Daedalus | Daedalus Genesis |
| 15 | PULSE Mobile | PULSE Genesis; compatibilidade Android segue pendente |
| 16 | SAPW | Sem medição independente SAPW |
| 17 | The Workshop | Guarda-chuva Workshop, não é experimento |
| 18 | ARES | ARES / Centurião |
| 19 | WOLF-VM | WOLF-VM |
| 20 | Argus | Argus |
| 21 | Cerberus | Cerberus original |
| 22 | Ouroboros | Ouroboros Low Level / Ouroboros II (evidências separadas) |
| 23 | Centurião | ARES / Centurião |
| 24 | Crypto Lab | Crypto Lab |
| 25 | Raven | Sem benchmark localizado; ver Raven / WolfHunter |
| 26 | HeartAI | HeartAI |
| 27 | WolfHunter | Sem benchmark localizado; ver Raven / WolfHunter |
| 28 | Protocolo Ruby | Protocolo Ruby |
| 29 | Orion Studio | Orion / Mintaka |
| 30 | Financial Hub | Sem medição localizada |
| 31 | Cofre da Alcateia | Sem medição localizada |
| 32 | The Arsenal | The Arsenal / Portal / Labs |
| 33 | News Hub | PULSE News Hub |
| 34 | Arsenal Steward | Arsenal Steward |
| 35 | Password Forge | Password Forge |
| 36 | Threat Watch | Threat Watch |
| 37 | Nexus | NEXUS-06 |
| 38 | Arsenal Mobile | Arsenal Mobile |
| 39 | Mirror | Mirror |
| 40 | Hades | HADES |
| 41 | SHROUD | SHROUD |
| 42 | NOVUM | NOVUM |
| 43 | RPG Table | Sem medição localizada; distinto de RPG Table 2 |
| 44 | RPG Table 2 | RPG Table 2 / Arcane Table |
| 45 | Network Scan Simple | Sem medição localizada e nenhuma sondagem executada |
| 46 | Grupo AMO | Sem medição localizada; protótipo visual |
| 47 | Hephaestus · C | Alinhamento e reset; 2 milhões de alocações em 12,373 ms CPU no caso documentado. |
| 48 | Titan · CPP | Colisão/reflexão; 100 discos × 1.000 passos em 284,712 ms. |
| 49 | Aegis · RUST | Verificação offline SHA-256; validação funcional, sem medição operacional. |
| 50 | Hermes · GO | Controles de concorrência e reinício em Go. |
| 51 | Midas · RUBY | Fixture de faturamento: 486 centavos. |
| 52 | Vulcan · ZIG | Controles put/get/delete entre processos. |
| 53 | Daedalus · ASM | ABI; 1 milhão de cálculos MDC em 24,317 ms CPU. |
| 54 | Pulse · KOTLIN | Dois JUnit e build SDK 35, sem Android em execução. |
| 55 | Imperium · JAVA | Fixture de estoque: 7/3, conforme o ledger. |
| 56 | Nexum · TYPESCRIPT | Três componentes e dois vínculos renderizados em Chromium. |
| 57 | Hydra · ELIXIR | Controle de publish/subscribe supervisionado; não é a Hidra criptográfica. |
| 58 | Logos · HASKELL | Comparação exata 1/3 ≥ 0,3; não confundir com Janus/Logos. |
| 59 | Athena · JULIA | Cinco asserções e média 0,400127 em 1 milhão de amostras. |
| 60 | Chronos · LUA | Transição determinística na fixture. |
| 61 | Gaia · PYTHON | Perturbação sintética de 2 °C; não é dado meteorológico observado. |
| 62 | Prisma · C | Um milhão de pixels PGM em 92 ms. |
| 63 | Kairos · CPP | 64 fixtures com comparação a oráculo e 100 mil tarefas em 286 ms. |
| 64 | Orbita · GO | Controles de ordem topológica e rejeição de dependência. |
| 65 | Balanca · RUBY | Controle de balanço por transação. |
| 66 | Viaduto · JAVA | Menor caminho de custo 5 na fixture. |
| 67 | Vigia · JS | Cálculo de p95 e distribuição 5xx na fixture. |
| 68 | Comporta · LUA | Espera controlada de token de 234 ms. |
| 69 | Inventario · BASH | Digest reproduzível na fixture. |
| 70 | Esquema · PYTHON | Controle de migração SQLite tudo-ou-nada. |
| 71 | Sincronia · PERL | Controle de escala e deslocamento SRT. |

## Próximos dados que faltam

1. **Termux real:** repetir a paridade do PULSE News Hub sem esperar pelo JDK; depois compilar e rodar o Genesis no ambiente ARM. Registrar separadamente emulador e aparelho.
2. **Genesis:** repetir o mesmo comparativo em sessão independente, registrar cota de CPU e, se for testar sustentação, medir temperatura e potência além de tempo e workspace.
3. **Prometheus e Horizon:** não promover o limiar não replicado. Para Horizon, iniciar a janela física sob carga só quando a bancada estiver autorizada e com condições térmicas registradas.
4. **Modelos:** manter [a revisão algébrica e estatística](https://github.com/kingmaker-lab/Projeto-Limiar/pull/45) perto dos dados. Não adiantar a campanha reservada para janeiro.
