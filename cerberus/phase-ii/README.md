# LIMIAR · CERBERUS FASE II

Serviço local de controle de configuração operado por CLI. AEGIS valida e autentica mudanças, ATLAS registra e ativa cada revisão, e PHOENIX restaura uma configuração anterior como nova revisão. Os três componentes compartilham o mesmo fluxo e o mesmo banco SQLite.

Este primeiro incremento controla uma política com `maintenance` e `max_connections`. O comando `status` publica o estado efetivo em JSON. O comando `serve` aplica a política a sessões TCP reais em `127.0.0.1`.

## Novo experimento de recuperação: EXP-CER-II-001

Esta extensão preserva o contrato de AEGIS, ATLAS e PHOENIX, mas acrescenta **backup consistente, verificação e recuperação após perda do arquivo SQLite**.

O módulo de snapshot utiliza a API nativa de backup do SQLite e armazena um pacote com o banco, manifesto SHA-256 e HMAC de domínio separado. A operação de verificação compara uma âncora armazenada em diretório separado com o histórico ativo, detectando reversão do banco para geração anterior quando o checkpoint permanece íntegro.

Com uma chave e banco já inicializados, use a partir da pasta phase-ii:

    python3 -m cerberus.snapshot --key operator.key --db state.sqlite create checkpoint-001
    python3 -m cerberus.snapshot --key operator.key --db state.sqlite verify checkpoint-001
    python3 -m cerberus.snapshot --key operator.key --db state.sqlite anchor checkpoint-001
    python3 -m cerberus.snapshot --key operator.key --db state.sqlite recover checkpoint-001 recovered.sqlite

O arquivo recuperado sempre é gravado em caminho **novo**, sem sobrescrever o banco ativo. O checkpoint deve ser armazenado em outra fronteira de escrita e com permissões restritas. A recuperação funcional não substitui backup remoto, armazenamento imutável ou identidade de operador separada.

Veja [protocolo experimental](docs/experiment-001-snapshot.md) e [ADR 003](docs/adr/003-snapshot-ancora.md). RPO/RTO sob carga e hardware N4020 continuam **a medir**.

## EXP-CER-II-002 · O Custo da Sobrevivência

A segunda bancada da pesquisa avalia **quanto custa manter um estado recuperável**. Compara baseline sem checkpoints, intervalos fixos de 5/15/60 minutos virtuais, contadores de 5/10 revisões e política adaptativa. Reutiliza o SQLite, AEGIS/ATLAS, snapshots e o consumidor TCP real (somente loopback), sem modificar seus contratos.

O benchmark mede CPU, bytes de escrita por processo, armazenamento dos snapshots, latência de aplicação e admissão TCP, RPO em gerações/tempo virtual e RTO proxy (verificar, recuperar e responder PING/PONG). **Métricas CI não são equivalentes a medições N4020**; a coleta no hardware-alvo ainda é pendente.

Executar a partir desta pasta, somente com dados descartáveis:

    python3 -m cerberus.exp002 --profile smoke --output-dir ./results-smoke-001
    python3 -m cerberus.exp002 --profile pilot --output-dir ./results-pilot-001

Depois da coleta, analise os contrastes pareados com:

    python3 -m cerberus.exp002_analysis ./results-pilot-001/results.json --output-dir ./analysis-pilot-001

O perfil full realiza 630 ensaios e muita escrita; comece pelo piloto antes de executá-lo no N4020. Escolha sempre um diretório de saída inexistente. [Metodologia, limites, matriz e comandos](docs/experiment-002-recovery-cost.md) · [ADR 004](docs/adr/004-cadencias-e-custo-de-recuperacao.md).

## Executar no Debian

Requer Python 3 e seu módulo SQLite. Validado no Debian 13 com Python 3.13, sem dependências Python externas e sem serviços de rede. Execute da raiz do projeto.

```sh
python3 -m unittest discover -s tests -v
```

Para operar com dados descartáveis, execute em Bash:

```bash
(
  set -e
  umask 077
  state_dir=$(mktemp -d)
  trap 'rm -rf -- "$state_dir"' EXIT
  cerberus() {
    python3 -m cerberus --key "$state_dir/operator.key" --db "$state_dir/state.sqlite" "$@"
  }

  cerberus keygen
  cerberus init
  printf '%s\n' '{"maintenance":true,"max_connections":200}' > "$state_dir/policy.json"
  cerberus seal --expected 0 "$state_dir/policy.json" > "$state_dir/change.json"
  cerberus apply "$state_dir/change.json"
  cerberus restore --expected 1 0
  cerberus status
)
```

O estado final deve ter geração 2, ação `restore`, origem 0 e política `{"maintenance":false,"max_connections":100}`. Gere uma chave separada por instância e mantenha banco, chave e arquivos de operação em um diretório privado.

Para iniciar o consumidor, execute `python3 -m cerberus --key operator.key --db state.sqlite serve` depois de inicializar o banco. A porta padrão é 8765. Use `--port 0` para deixar o sistema escolher uma porta livre. O servidor anuncia o endereço em JSON. Um cliente recebe o resultado da admissão e, quando admitido, pode enviar `PING` seguido de quebra de linha para receber `PONG`.

- [Arquitetura e fronteira de confiança](docs/architecture.md)
- [ADR 001 · Uma transação por revisão](docs/adr/001-estado-transacional.md)
- [ADR 002 · Autenticação local e controle de geração](docs/adr/002-autenticacao-local.md)
- [Backlog e critérios de aceite](docs/backlog.md)
- [Histórico e integração GitHub](docs/history.md)
- [Evidência local](docs/verification.md)
- [Novo experimento de snapshot e recuperação](docs/experiment-001-snapshot.md)
- [ADR 003 · Snapshot, recuperação e âncora](docs/adr/003-snapshot-ancora.md)
- [EXP-CER-II-002 · O Custo da Sobrevivência](docs/experiment-002-recovery-cost.md)
- [ADR 004 · Comparação de cadências e orçamento de perda](docs/adr/004-cadencias-e-custo-de-recuperacao.md)
- [Modelos executáveis em Assembly, Java e Pascal](models/README.md)
- [Testemunha de continuidade em Ruby](ruby-witness/README.md)
- [Motor determinístico de admissão em Lua](lua-policy/README.md)
