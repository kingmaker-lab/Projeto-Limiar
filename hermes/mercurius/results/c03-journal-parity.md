# Mercurius · Paridade do C03 persistido

**PASS** · PostgreSQL 17.12 e SQLite 3.54.1, executados localmente
com Node 24.24.0 e o oráculo Go 1.24.4.

| Verificação | Resultado em cada banco |
| --- | ---: |
| Líquidos calculados por Go e aceitos pelo ABAP | 1.003 |
| Declarações com ±1 centavo, rejeitadas como esperado | 2.006 |
| Divergências contra Go | 0 |
| Registros / resultados após reabrir | 3.014 / 3.014 |
| Eventos de auditoria | 6.028 |

Os dois bancos produziram objetos de evidência idênticos. Cada banco
preservou o payload e o hash dos dois registros históricos, manteve o
consolidado e retomou o pendente. O ensaio confirmou idempotência e
conflito de chave, rollback após SIGKILL do cliente com a transação
aberta e consolidação única na retomada. Após a execução local, não
restaram esquemas temporários Hermes no PostgreSQL descartável.

SHA-256 da evidência compartilhada:
`c2a2bcb9317038a3c3d8c361847e33a0440e3b277a050c4526e2eec8b4205fef`.

O ensaio cobre a interrupção do trabalhador com o servidor PostgreSQL
em execução. SAP nativo e falhas do servidor ficam fora da rodada.

[JSON SQLite](c03-parity-sqlite.json) · [JSON PostgreSQL](c03-parity-postgres.json)
