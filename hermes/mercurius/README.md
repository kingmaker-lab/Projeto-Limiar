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

### Conferir os relatórios arquivados sem o Render

Da pasta `hermes/mercurius`, com Node.js 22.13+:

```sh
node verify-archive.mjs
node --test verify-archive.test.mjs
```

Não precisa de `npm ci`, Docker, credenciais ou acesso à rede. O verificador
confere os SHA-256 dos oito arquivos JSON versionados e recalcula sete
hashes de evidência a partir dos objetos originais. Cruzamos os pilotos
locais SQLite/PostgreSQL, o resumo histórico do Render, a paridade C03
entre bancos, a reinicialização PostgreSQL e duas rodadas de restauração.
Os hashes dos arquivos são uma referência versionada, não uma assinatura.

O [resumo Render arquivado](results/render-postgresql-17-2301.json) é
de 3 de dezembro de 2026. Como não contém os snapshots, ele é comparado
à evidência local recalculada; não é uma nova consulta ao Render nem uma
prova da disponibilidade do banco. Os JSONs de restauração registram os
tamanhos e hashes dos backups, mas não contêm os arquivos binários de backup.
A verificação não conclui que um backup binário está disponível ou foi
revalidado. Para reproduzir a perda de volume, use o runner de laboratório
[descrito abaixo](#c03-após-perda-do-volume-postgresql), nunca o banco
hospedado. Cada tentativa deve ser executada em servidor e volume descartáveis.

## Lote sintético com oráculo Go

Com Node.js 24 e Go 1.24 disponíveis:

```sh
npm ci
npm run build
node batch.mts 2301 1000 > batch-2301.json
```

O runner TypeScript executa a classe ABAP transpilada pelo mesmo caminho
do piloto. O oráculo Go calcula os códigos esperados para cada documento
e qualquer diferença encerra a CLI com erro. Para C03, este incremento
verifica somente valores inteiros em centavos, incluindo zero líquido e
o limite de 32 bits. Arredondamento decimal e tributos ficam fora desta rodada.

C04 verifica duplicatas e mutações da chave contra o snapshot persistido.
O conflito é retornado ao chamador e o snapshot permanece igual. Em C06,
uma exceção após gravar o resultado dentro da transação deixa apenas a
recepção gravada. Uma nova tentativa consolida o mesmo documento. C07
reutiliza o piloto com SIGKILL. C12 compara a evidência de duas execuções
da mesma seed e exige que o hash do estado final mude com outra seed.

Tempo, throughput e percentis medem o trecho sequencial de recepção e
consolidação do lote. A latência inclui os dois commits por documento.
O RSS é o pico do processo Node até o fim das verificações do lote,
em KiB no Linux. O oráculo Go, a geração de massa, a verificação de
invariantes e o piloto de recuperação ficam fora da janela de throughput.
As medições ficam fora do hash determinístico. O relatório soma
dois documentos adicionais, usados em C05 e C06, nas contagens do estado final.

[Relatório da execução local](results/batch-2301.md)

C05 libera dois processos para disputar a mesma chave no mesmo arquivo SQLite.
A evidência local usa o runtime do transpiler e transações SQLite em WAL
com sincronização FULL. A execução nativa no SAP precisaria validar tipos
ABAP, Open SQL, limites da unidade lógica de trabalho, bloqueios e recuperação
em HANA. O caminho PostgreSQL permanece no teste de paridade do piloto.

## C03 · Conciliação com arredondamento decimal

```sh
npm run build
node c03.mts > c03-decimal.json
```

A classe ABAP calcula o líquido em ponto fixo, com quatro casas decimais
e magnitude de até 100.000,0000 por operando. Depois de subtrair o desconto,
arredonda uma vez para centavos. Nos empates, arredonda para longe de zero.
A divisão inteira e o resto tornam explícito o tratamento da meia unidade
de centavo. O runner converte a entrada textual em unidades de 0,0001
e formata a resposta. O oráculo Go recebe os decimais como texto e usa
racionais exatos para calcular e arredondar o líquido.

A CLI C03 verifica a aritmética isoladamente. A CI repete o C03 e compara
os relatórios, que incluem o hash de todos os resultados.

### C03 no journal persistido

`receive` aceita o contrato explícito `amountVersion: 'decimal-v1'`. Por
exemplo, com `gross: '1.0050'`, `discount: '0'` e `declaredNet: 101`,
o ABAP aceita o documento. Bruto e desconto chegam como texto de até
quatro casas e são armazenados no payload como unidades inteiras de
0,0001. O líquido declarado continua em centavos inteiros. As validações
de tipo de documento e de bruto e desconto continuam no ABAP.

A versão integra o hash do payload. Grafias equivalentes, como
`1.005` e `1.0050`, são duplicatas. Alterar o valor ou trocar a
versão na mesma chave produz conflito. Payloads históricos sem versão
continuam pelo caminho em centavos e preservam seus hashes.
O esquema SQLite permanece o mesmo. O resultado consolidado guarda o
código de validação e a auditoria é confirmada na mesma transação.

```sh
npm run build
node decimal-journal.mts > c03-journal.json
```

[Relatório de paridade no journal](results/c03-journal.md)

Para reproduzir no PostgreSQL 17, defina `HERMES_DATABASE_URL` fora do
repositório, apontando para um banco de laboratório com permissão de
criar esquema. O runner cria um esquema isolado e remove esse esquema
ao terminar.

```sh
node decimal-journal.mts sqlite > c03-journal.json
node decimal-journal.mts postgres > c03-journal-postgres.json
```

A CI compara todo o objeto de evidência, incluindo o hash do snapshot
final, e publica os relatórios por banco. Os metadados de runtime ficam
fora do hash. [Relatório de paridade entre bancos](results/c03-journal-parity.md)

### C03 após interrupção do servidor PostgreSQL

Com Docker disponível, execute `npm run build` e depois
`node postgres-server-recovery.mjs`. O runner cria um contêiner PostgreSQL
17 descartável com porta acessível apenas localmente. Envia SIGKILL ao
servidor depois que o trabalhador confirma o INSERT ainda sem commit,
reinicia o mesmo contêiner e confere o journal, os resultados e a auditoria.
O contêiner e seu volume de teste são removidos ao terminar.
[Relatório e evidência](results/c03-server-recovery.md)

### C03 após perda do volume PostgreSQL

Com Docker disponível, execute `npm run build` e depois
`node postgres-backup-restore.mjs`. O runner cria dois volumes
descartáveis com nomes aleatórios. Faz um backup lógico do esquema Hermes
com `pg_dump`, remove o volume de origem e restaura o backup em um
cluster novo com `pg_restore`. A evidência registra o tamanho e SHA-256
do backup, além dos snapshots antes da perda, após restaurar e após retomar.
[Relatório e evidência](results/c03-backup-restore.md)

## Vitrine independente do Render (2027)

Gere o acervo estático somente após a validação offline. O processo não usa
PostgreSQL, credenciais, dependências npm ou chamadas de rede:

```sh
node --test verify-archive.test.mjs build-static-archive.test.mjs
node build-static-archive.mjs dist-archive
python3 -m http.server 4173 --bind 127.0.0.1 --directory dist-archive
```

A saída contém `index.html`, `style.css`, `report.json` e `_headers`
para Cloudflare Workers Static Assets, sem função de runtime nem banco
conectado. O JSON preserva o relatório histórico de 03/12/2026, a revisão
original, o SHA-256 de evidência e o escopo da verificação offline. Não
representa telemetria atual. A geração verifica os oito arquivos fixados
antes de gravar a saída; arquivos alterados ou ausentes interrompem o build.

Para repetir a execução real, mantenha o piloto e os runners descritos
acima: PostgreSQL 17 isolado e descartável (local ou em CI), nunca o banco
hospedado de produção. O PostgreSQL gratuito do Render é temporário. O
relatório estático continua disponível independentemente dessa instância.
Para uma nova edição, preserve a evidência anterior, atualize os arquivos
fixados e as referências de proveniência, execute os testes e publique
somente a versão validada. Não confunda o acervo histórico com nova medição.
