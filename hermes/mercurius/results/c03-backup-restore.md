# Mercurius · C03 após perda do volume PostgreSQL

**PASS** em duas rodadas locais com PostgreSQL 17.12. O runner removeu
o volume de origem e conferiu que o cluster vazio de destino tinha
outro identificador. Cada backup lógico tinha 5.661 bytes.

| Momento | Journal | Resultados | Auditoria |
| --- | ---: | ---: | ---: |
| Ponto do backup | 3 | 2 | 5 |
| Após restaurar em volume novo | 3 | 2 | 5 |
| Após retomar o C03 e reabrir a conexão | 3 | 3 | 6 |

O restore preservou os payloads e hashes, o histórico aceito, o decimal
já rejeitado e o decimal pendente. O C03 pendente foi aceito e ganhou
um resultado e um evento final. Reprocessá-lo retornou
`ALREADY_FINALIZED`. O documento confirmado depois do backup ficou
fora da restauração, como esperado para esse ponto de recuperação.

Os snapshots das duas rodadas produziram evidência idêntica, com SHA-256
`4cf2bf93067ee0cb2ea5cc4b95c33d199c37fb2915acda85035e5cf406e65d88`.
Os arquivos de backup têm hashes próprios, registrados nos JSONs.

[Execução 1](c03-backup-restore.json) · [Execução 2](c03-backup-restore-repeat.json)
