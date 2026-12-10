# Mercurius · Relatório do lote SQLite

**PASS** · Intel(R) Celeron(R) N4020 CPU @ 1.10GHz · Linux x64 · Node v24.24.0 · SQLite 3.54.1 · Go 1.24.4.

Cada rodada processou 1.000 documentos pelo ABAP transpilado. O oráculo Go concordou com todos os códigos. Foram 700 aceitos, 100 com líquido divergente, 100 com valores inválidos e 100 de tipo desconhecido.

| Evidência | Tempo (ms) | Docs/s | p50 (ms) | p95 (ms) | p99 (ms) | Pico RSS (KiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [2301 · rodada 1](batch-2301.json) | 575,85 | 1.736,56 | 0,390 | 1,168 | 4,238 | 104.532 |
| [2301 · rodada 2](batch-2301-repeat.json) | 1.560,67 | 640,75 | 0,390 | 9,096 | 19,171 | 105.536 |
| [2303 · rodada 3](batch-2303.json) | 989,54 | 1.010,57 | 0,396 | 4,735 | 11,419 | 104.392 |

| Cenário | Resultado observado |
| --- | --- |
| C01 | Documentos válidos aceitos e auditados. |
| C03 · centavos inteiros | Paridade com Go, incluindo líquido zero e valor máximo de 32 bits. |
| C04 | Reenvio e mutação retornaram duplicata e conflito, respectivamente, com snapshot consolidado idêntico. |
| C05 | Dois processos disputaram uma chave. Houve uma recepção, uma duplicata e uma consolidação. |
| C06 | A exceção após gravar o resultado desfez a operação. A nova tentativa consolidou o documento. |
| C07 | Após SIGKILL, só a recepção estava gravada. A retomada consolidou o documento uma vez. |
| C12 | A seed 2301 reproduziu a evidência integral. A seed 2303 mudou o hash do estado. |

Ao reabrir a base do lote, havia 1.002 documentos, 1.002 resultados, 2.004 eventos de auditoria e zero pendências. As contagens incluem os casos adicionais C05 e C06. C07 usa o banco isolado do piloto.

SHA-256 da evidência 2301 nas duas rodadas: `7ba761159f797d552c3a98b0c500871092390b0387246bac56e78559ac1d32f5`.

[Comandos, escopo e metodologia](../README.md#lote-sintético-com-oráculo-go)
