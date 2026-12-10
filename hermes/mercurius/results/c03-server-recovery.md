# Mercurius · C03 após parada abrupta do PostgreSQL

**PASS** · Duas rodadas locais com PostgreSQL 17.12 produziram JSON idêntico.

| Momento | Journal | Resultados | Auditoria |
| --- | --- | ---: | ---: |
| Antes da parada | Histórico aceito, decimal recebido | 1 | 3 |
| Após reiniciar o mesmo contêiner | Snapshot idêntico ao anterior | 1 | 3 |
| Após retomar e reabrir | Ambos aceitos | 2 | 4 |

O trabalhador confirmou o INSERT do resultado decimal dentro da
transação aberta. O servidor recebeu SIGKILL e o contêiner saiu com
código 137. A hora de início do postmaster mudou depois do reinício.
O PostgreSQL estava com `fsync` e `synchronous_commit` ligados.

A recepção e a auditoria inicial sobreviveram. O resultado sem commit
foi revertido. A retomada aceitou o líquido de 101 centavos e registrou
um único evento final para o documento decimal. Novas tentativas
retornaram duplicata na recepção e `ALREADY_FINALIZED` no processamento.

O ensaio cobre a parada abrupta do servidor descartável com o volume
mantido entre a parada e o reinício. Perda de energia ou de volume
ficam fora do ensaio.

[Evidência JSON](c03-server-recovery.json)
