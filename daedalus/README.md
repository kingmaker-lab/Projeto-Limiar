# Protocolo Daedalus · Genesis 0.1.2

O agente Node.js coleta CPU, RAM e disco do host e envia um heartbeat autenticado ao núcleo Java 21. O núcleo guarda as 120 amostras mais recentes por agente no SQLite e entrega o estado ao painel JavaScript por SSE. O fluxo é apenas observacional.

## Executar localmente

Requer Java 21, Maven, Node.js 20.3 ou superior e OpenSSL para gerar o token. Os comandos partem da raiz do repositório. O primeiro build baixa as dependências do Maven.

```bash
mvn -B -ntp -f daedalus/pom.xml package
(
  umask 077
  state_dir=$(mktemp -d)
  trap 'rm -rf -- "$state_dir"' EXIT
  token=$(openssl rand -hex 32)
  export DAEDALUS_AGENT_TOKENS=$(printf '{"local":"%s"}' "$token")
  export DAEDALUS_DB="$state_dir/genesis.sqlite"
  java -jar daedalus/target/daedalus-0.1.2.jar &
  server=$!
  trap 'kill "$server" 2>/dev/null || true; wait "$server" 2>/dev/null || true; rm -rf -- "$state_dir"' EXIT
  unset DAEDALUS_AGENT_TOKENS
  DAEDALUS_AGENT_ID=local DAEDALUS_AGENT_TOKEN="$token" node daedalus/agent/agent.mjs
)
```

Abra [o painel local](http://127.0.0.1:8080/) enquanto o comando estiver em execução. O agente tenta novamente caso o núcleo ainda esteja iniciando. O diretório da demonstração é descartado ao sair. Para conservar o estado, inicie o núcleo com `DAEDALUS_DB` apontando para um arquivo em um diretório privado permanente.

```bash
curl -fsS http://127.0.0.1:8080/health
curl -fsS http://127.0.0.1:8080/api/v1/agents
curl -fsS http://127.0.0.1:8080/api/v1/audit
curl -N http://127.0.0.1:8080/api/v1/events
```

## Configuração

| Variável | Predefinição e uso |
| --- | --- |
| `DAEDALUS_AGENT_TOKENS` | Obrigatória no núcleo. Objeto JSON de IDs para tokens individuais. |
| `DAEDALUS_DB` | `daedalus.sqlite`. O processo precisa de acesso de escrita ao diretório. |
| `DAEDALUS_PORT` | `8080`. Use `0` para uma porta livre anunciada na saída. |
| `DAEDALUS_OFFLINE_SECONDS` | `35`. Faixa de 5 a 3600. Configure acima do intervalo do agente com margem para falhas transitórias. |
| `DAEDALUS_AGENT_ID` | Obrigatória no agente. De 1 a 64 caracteres ASCII alfanuméricos, hífen ou sublinhado, começando por alfanumérico. |
| `DAEDALUS_AGENT_TOKEN` | Obrigatória no agente. De 32 a 128 caracteres ASCII alfanuméricos, hífen ou sublinhado. |
| `DAEDALUS_URL` | `http://127.0.0.1:8080`. HTTPS é aceito. HTTP fica restrito a `127.0.0.1`. |
| `DAEDALUS_INTERVAL_MS` | `10000`. Faixa de 2000 a 300000. |
| `DAEDALUS_DISK_PATH` | Diretório corrente. Selecione um caminho no sistema de arquivos a monitorar. |

Use um token aleatório distinto por ID. Mantenha os valores no ambiente de cada processo e as permissões do banco restritas com um diretório privado e `umask 077`. O núcleo lê as credenciais na partida. Reinicie-o para rotacionar ou revogar um token.

O núcleo escuta apenas em `127.0.0.1`, aceita `Host` igual a `127.0.0.1` ou `localhost` com porta opcional, e reserva as rotas de leitura para um ambiente local confiável. Em um proxy HTTPS, preserve o acesso privado de leitura, reescreva o `Host` de origem para loopback e desative o buffering do SSE. Os tokens dos agentes autenticam escrita e identificam um único ID.

## Contrato e armazenamento

- `POST /api/v1/agents/{id}/register` recebe `{}` e retorna 201 no primeiro registro ou 200 nas repetições. O primeiro registro e a auditoria são gravados na mesma operação.
- `POST /api/v1/agents/{id}/heartbeat` recebe os cinco campos `cpuPercent`, `ramUsed`, `ramTotal`, `diskUsed` e `diskTotal`. Responde 204 ao gravar, 404 sem registro e 429 para menos de um segundo entre amostras aceitas do mesmo agente. Os cinco campos continuam obrigatórios. Uma leitura indisponível usa `null` nos campos correspondentes, com os dois valores de RAM ou disco sempre presentes em par. Um heartbeat com todas as leituras indisponíveis ainda atualiza a presença do agente. Ambos os POSTs exigem Bearer e JSON de até 1 KiB.
- `GET /api/v1/agents` lista estado e última amostra. Timestamps são milissegundos desde a época Unix e usam o relógio do núcleo. Agentes ficam em `pending` até o primeiro heartbeat, em `online` enquanto recentes e em `offline` quando vencem. `lastValidAt` informa o horário da última leitura válida de CPU, RAM e disco separadamente. Um agente online pode ter coleta degradada.
- `GET /api/v1/agents/{id}/history` retorna as amostras da mais recente para a mais antiga, cada uma com `receivedAt` em milissegundos Unix. Um agente cadastrado sem amostras retorna uma lista vazia. Um ID desconhecido retorna 404. O painel permite consultar esse histórico por agente. Amostras parciais preservam os campos indisponíveis como `null`.
- `GET /api/v1/events` publica eventos `agents` com a mesma lista quando ela muda, com verificação a cada dois segundos. Há até oito conexões SSE simultâneas e o navegador reconecta automaticamente. Após uma falha HTTP que encerre o SSE, o painel tenta novamente com espera progressiva de até 30 segundos.
- `GET /api/v1/audit` apresenta os registros de cadastro. `GET /health` verifica se o núcleo consegue consultar o banco.

A CPU representa tempo ocupado no intervalo de observação, agregado entre núcleos. RAM usada é total menos memória livre reportada pelo Node.js e pode incluir cache. Disco usado é o total de blocos menos todos os blocos livres (incluindo os livres reservados ao sistema), para o caminho configurado. RAM e disco são reportados em bytes inteiros. O painel mostra GiB. A consulta de disco tem espera máxima de 750 ms por tentativa e mantém uma única consulta ao sistema de arquivos em andamento, mesmo se ela travar.

A Genesis armazena até 100 agentes e mantém até 120 amostras por agente. Cada heartbeat aceito atualiza o estado, grava a nova amostra e remove o excedente na mesma operação SQLite. Na primeira abertura de um banco 0.1.0 ou 0.1.1, a migração preserva o histórico existente e inicializa `lastValidAt` a partir da última leitura de cada agente. Faça uma cópia do banco antes de atualizar se precisar voltar à versão anterior. A auditoria registra cadastros. O projeto usa uma única instância Java por banco SQLite e uma conexão serializada. O histórico tem retenção por quantidade de amostras, sem janela fixa em horas. A remoção de agentes via API e o controle remoto estão fora do escopo da Genesis. O desenho usa o servidor HTTP do JDK com virtual threads e o agente usa somente APIs nativas do Node.js.

## Verificar

```bash
mvn -B -ntp -f daedalus/pom.xml package
node --check daedalus/agent/agent.mjs
node --input-type=module --check < daedalus/src/main/resources/web/app.js
python3 daedalus/tests/smoke.py
```

O teste requer Python 3, usa porta e banco temporários, inicia o agente real e verifica autenticação, validação, duas amostras entregues por SSE, coleta de CPU e RAM durante uma falha real de disco, recuperação com o agente ativo, transição offline, integridade do SQLite, recuperação após reinício, migração do esquema anterior e retenção das 120 amostras mais recentes.

### Verificação local observada na 0.1.0

O teste passou em um Intel Celeron N4020 com Java 21.0.13.1, Maven 3.9.12 e Node.js 22.22.0. Uma amostra do teste registrou CPU de 100%, RAM de 3.275.231.232 / 3.926.794.240 bytes e disco de 311.922.688 / 1.963.397.120 bytes no sistema de arquivos temporário usado pela verificação. Esses valores são uma leitura do host durante o teste. A seção seguinte registra a medição dos processos na 0.1.2.

No Chrome, o painel saiu do estado vazio, exibiu CPU, RAM e disco com o agente online e marcou o agente offline após encerrar o processo Node.js. A página permaneceu aberta durante a transição.

### Consumo observado na 0.1.2

No Intel Celeron N4020, com Java 21.0.13.1 e Node.js 22.22.0, medi dois pares novos de processos, cada um com SQLite local, um agente e sem navegador ou conexão SSE. Após a primeira amostra e cinco segundos de espera, cada cenário foi observado por 30 segundos.

| Cenário | Amostras adicionais | CPU Java | RSS Java | CPU Node.js | RSS Node.js |
| --- | ---: | ---: | ---: | ---: | ---: |
| Repouso, heartbeat a cada 300 s | 0 | 0,17% | 73,81 MiB | 0,17% | 35,04 MiB |
| Coleta, heartbeat a cada 2 s | 15 | 0,67% | 73,76 MiB | 0,90% | 43,82 MiB |

CPU é a média por processo em relação a um núcleo lógico, calculada pela diferença dos contadores de tempo de usuário e sistema em `/proc`. RSS é o maior valor de memória residente observado nas leituras em intervalos de um segundo. Foi uma única execução por cenário, com um agente. Os números descrevem aproximadamente esse ambiente e não estabelecem capacidade sob carga.

Reproduza no Linux depois de compilar o pacote, com Java e Node.js no caminho de execução:

```bash
python3 daedalus/tests/resources.py --seconds 30
```

### Escala local com múltiplos agentes

O ensaio no Intel Celeron N4020 usou Java 21.0.13.1, Node.js 22.22.0 e um processo Node.js real por agente. Em cada rodada, o núcleo iniciou com um banco SQLite vazio e os agentes coletaram a cada 2 segundos. A janela de 30 segundos começou depois que todos estavam online e enviando CPU, RAM e disco, seguida de 5 segundos de espera. Não havia navegador nem sessões SSE ativas.

| Agentes | Heartbeats gravados | Maior intervalo por agente | CPU Java | RSS Java | CPU Node.js total | RSS Node.js combinado |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 15 | 2.069 ms | 0,60% | 76,03 MiB | 0,43% | 44,86 MiB |
| 4 | 60 | 2.073 ms | 1,23% | 73,93 MiB | 1,60% | 180,91 MiB |
| 8 | 120 | 2.069 ms | 2,20% | 78,35 MiB | 3,67% | 373,96 MiB |
| 16 | 240 | 2.047 ms | 5,77% | 97,75 MiB | 7,83% | 744,79 MiB |

Todos os agentes gravaram 15 heartbeats por rodada e estavam online com as três leituras ao final. O maior intervalo foi calculado a partir dos timestamps de recebimento registrados pelo núcleo. A CPU usa um núcleo lógico como referência. O RSS combinado é o maior valor da soma das leituras de RSS dos processos Node.js em um mesmo ciclo de observação, com amostragem a cada segundo. Páginas compartilhadas podem aparecer no RSS de vários processos.

A rodada de 16 agentes sustenta 8 heartbeats por segundo em média durante a janela medida. Como núcleo e agentes rodaram na mesma máquina, o custo agregado de Node.js inclui os 16 processos locais. Uma execução curta por cenário mede a capacidade observada nesse recorte. Falta avaliar sessões SSE, agentes remotos e carga sustentada.

```bash
python3 daedalus/tests/resources.py --seconds 30 --agents 1 4 8 16
```

### Ingestão com oito visualizadores SSE

Em uma segunda rodada no N4020, 16 agentes locais enviaram heartbeat a cada 2 segundos. Comparei duas janelas de 75 segundos com instalações novas, uma sem assinantes e outra com oito clientes HTTP lendo SSE, o limite configurado no núcleo. Cada janela começou após todos os agentes e assinantes estarem prontos e cinco segundos de espera. Os clientes verificaram que cada snapshot recebido continha os 16 agentes online com CPU, RAM e disco. Eles tentaram reconectar três segundos após o encerramento da conexão.

| Clientes SSE | Heartbeats | Maior intervalo de heartbeat | CPU Java | RSS Java | CPU Node.js total | RSS Node.js combinado |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 592 | 2.090 ms | 3,79% | 97,53 MiB | 6,35% | 758,32 MiB |
| 8 | 597 | 2.053 ms | 5,45% | 105,60 MiB | 5,40% | 768,62 MiB |

Com oito clientes SSE, cada visualizador recebeu 36 snapshots durante a medição e reconectou uma vez. Houve 16 conexões aceitas e nenhum HTTP 503. O maior intervalo entre snapshots recebidos por um visualizador foi 5.012 ms. O maior intervalo entre heartbeats do mesmo agente permaneceu em 2.053 ms nessa rodada. As contagens por agente foram de 37 a 38, conforme o alinhamento de cada heartbeat com a janela de 75 segundos.

Os números de CPU e RSS são observações de uma execução por cenário. O teste usa clientes HTTP em loopback e cobre um ciclo de renovação da conexão SSE. Sessões reais no navegador, redes remotas e operação por horas ainda precisam de medição.

```bash
python3 daedalus/tests/resources.py --seconds 75 --agents 16 --viewers 0 8
```
