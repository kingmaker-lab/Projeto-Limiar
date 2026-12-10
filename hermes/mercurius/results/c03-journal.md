# Mercurius · C03 no journal SQLite

**PASS** · Node 24.24.0, SQLite 3.54.1 e Go 1.24.4. Duas rodadas
locais produziram relatórios idênticos byte a byte.

| Verificação | Resultado por rodada |
| --- | ---: |
| Líquidos de referência calculados pelo oráculo Go | 1.003 |
| Documentos aceitos com o líquido do oráculo | 1.003 |
| Rejeições esperadas com um centavo a mais ou a menos | 2.006 |
| Divergências em relação ao oráculo | 0 |
| Registros e resultados reabertos no mesmo journal | 3.014 de cada |
| Eventos de auditoria após reabrir | 6.028 |

Os 3.014 registros incluem os 3.009 documentos da comparação com Go,
dois documentos históricos e três controles decimais. Um histórico
consolidado preservou o estado e a auditoria. O histórico pendente
foi consolidado pelo contrato original. Os dois preservaram o payload
e a impressão digital originais.

A repetição com outra grafia decimal foi detectada como duplicata.
Mudanças de valor ou versão na mesma chave retornaram conflito.
O SIGKILL após o INSERT do resultado deixou somente a recepção gravada.
A retomada confirmou resultado e auditoria uma vez.

SHA-256 da evidência: `c2a2bcb9317038a3c3d8c361847e33a0440e3b277a050c4526e2eec8b4205fef`.

O ensaio persistido usa SQLite e ABAP transpilado. A execução decimal
persistida em PostgreSQL e a execução SAP nativa seguem sem validação.

[Evidência JSON](c03-journal.json) · [Reprodução e contrato](../README.md#c03-no-journal-persistido)
