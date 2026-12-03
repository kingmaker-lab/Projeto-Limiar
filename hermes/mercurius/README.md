# HERMES-EXP-001 · Mercurius

Piloto de validação e conciliação de documentos sintéticos NF-e/CT-e. Não usa
XML fiscal real nem implementa obrigações legais. A regra está em ABAP e é
transpilada pelo abaplint. O harness JavaScript cuida da interface com SQLite
e PostgreSQL, não das regras de conciliação. Esta fase não valida SAP BTP/HANA,
Open SQL nativo, concorrência de múltiplos trabalhadores nem perda de energia.

## Reproduzir

Node.js 22.13+ (evidências abaixo: 24.22.3).

```sh
npm ci
npm test
node pilot.mjs sqlite 2301
```

Com a variável `HERMES_DATABASE_URL` definida fora do repositório, rode
`npm test` para comparar os dois bancos, ou `node pilot.mjs postgres 2301`
para obter só o relatório PostgreSQL. A credencial deve ter permissão para
criar esquema. Use um banco de laboratório, nunca o banco de produção.
Cada rodada cria e remove um esquema próprio com nome aleatório. Arquivos
SQLite também são temporários. Uma falha brusca do processo principal pode
deixar um esquema temporário, que deve ser investigado antes de remover.

## Cenários provados

| Caso | Invariante observado |
|---|---|
| C01: válido | Documento aceito com um resultado consolidado. |
| C04: repetido | Duplicata, conflito de chave e reprocessamento não alteram o estado nem a auditoria. |
| C07: interrupção | O pai envia SIGKILL após o INSERT não confirmado. O journal sobrevive; o resultado parcial e o evento final não existem ao reabrir. A retomada consolida uma vez. |
| Controle negativo | Líquido informado divergente é rejeitado pelo código ABAP e fica auditado. |

Com seed 2301, duas execuções SQLite iguais e uma PostgreSQL 17.12 local
produziram o mesmo SHA-256 de evidência:
`8bf578baff9675ab7a9320d1021487e62f69c07283cd5c4eb3aa5b3dfb713dd6`.
O hash cobre cenários, snapshot pós-falha e estado final, excluindo nome do
banco e metadados do ambiente. A seed 2303 mudou o hash como esperado.

- [SQLite local](results/sqlite-2301.json)
- [PostgreSQL 17 local](results/postgresql-17-local-2301.json)

## Render gratuito

O Blueprint em `hermes/mercurius/render.yaml` define um banco PostgreSQL
isolado, sem ingresso externo, e um serviço Node free na mesma região.
A URL interna é injetada pelo Render, sem credenciais no Git. O serviço
executa o teste ao iniciar e só serve um resumo sintético em `/report.json`;
não recebe documentos ou permite disparar testes via API. `/healthz` indica
que o processo web está em execução, não que o experimento passou.
A instância gratuita do PostgreSQL tem validade limitada; o material para
reprodução continua no GitHub.
