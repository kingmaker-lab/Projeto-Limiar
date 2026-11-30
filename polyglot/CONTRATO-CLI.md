# Contrato CLI

A primeira migração cobre Prisma, Órbita, Balança, Viaduto, Vigia e Sincronia. Todos oferecem `--help` e `--version`. Ferramentas que leem stdin podem receber um arquivo por redirecionamento. Balança e Vigia também aceitam o caminho diretamente.

| Código | Significado |
| --- | --- |
| 0 | Operação concluída |
| 1 | Argumento inválido, entrada malformada ou fora dos limites |
| 2 | Entrada válida sem solução ou que viola uma regra de domínio |
| 3 | Falha de I/O detectada |

Órbita retorna 2 para ciclo, Balança retorna 2 para lançamentos desequilibrados e Viaduto retorna 2 para um destino conhecido inalcançável. A saída normal permanece no formato de cada ferramenta. Diagnósticos vão para stderr. Os demais comandos mantêm suas interfaces anteriores, inclusive o Aegis usado na auditoria climática.

| Ferramenta | Saída com `--json` |
| --- | --- |
| Prisma | Objeto com dimensões, percentis e bins ordenados por intensidade |
| Órbita | Lista de ondas no sucesso e objeto com caminho fechado em caso de ciclo |
| Balança | Objeto com saldos no sucesso e IDs ordenados das transações no caso de desequilíbrio |
| Viaduto | Objeto com custo e caminho ou erro de destino inalcançável |
| Vigia | Lista de serviços ordenada pelo identificador, com contagens e limite superior de p95 |

Sincronia mantém a saída em SRT. Rode `bash polyglot/test-cli.sh` na raiz para verificar as interfaces em subprocessos com GCC, Go, JDK, Ruby, Node.js, Perl e jq.
