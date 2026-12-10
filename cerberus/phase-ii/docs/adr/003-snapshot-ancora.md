# ADR 003 · Snapshot consistente e âncora independente

**Estado:** proposta experimental, 10/12/2026.

## Contexto

CERBERUS Fase II já registra revisões autenticadas por HMAC e oferece recuperação lógica da política. Isso não restaura o banco quando o arquivo SQLite é perdido e não detecta a substituição de toda a base por uma cópia antiga, mas válida.

## Alternativas

1. Operar sem backup: simples, mas um erro de armazenamento perde revisões e estado.
2. Copiar o arquivo SQLite diretamente: cópia pode ser inconsistente durante transações ou WAL.
3. SQLite Backup API + manifesto HMAC + verificação integral da história: cria ponto de recuperação verificável.

## Decisão experimental

Adotamos a terceira opção como módulo isolado de snapshot, preservando AEGIS, ATLAS, PHOENIX e as rotas públicas existentes.

A API de backup do SQLite copia uma imagem consistente para diretório novo. O pacote inclui snapshot.sqlite e manifest.json, com SHA-256 do arquivo, geração, MAC da revisão ativa, timestamp e um HMAC-SHA-256 de domínio separado. Cada revisão armazenada é validada, exigindo histórico contíguo.

A recuperação é feita exclusivamente em caminho novo. Uma operação de verificação compara a história viva com a geração e o MAC registrados em um checkpoint independente; mudanças posteriores legítimas são permitidas, rollback abaixo da âncora é recusado.

## Limites e ameaça

Uma âncora somente melhora a detecção se quem altera o banco não puder alterar o checkpoint. Se o atacante controlar o banco, o arquivo de âncora e a chave de 32 bytes, ele poderá produzir uma história aparentemente válida. Uma âncora no mesmo disco, mesmo usuário e mesmas permissões NÃO é proteção forte contra rollback malicioso.

O mecanismo não cifra backups, não cria identidade de aprovador, não oferece serviço remoto, retenção imutável, sincronização entre locais, transação atômica em dois volumes ou garantia de recuperação após falha total de mídia. O pacote deve ser protegido por ACL e armazenamento separado, com testes de recuperação. Um pacote incompleto deve falhar na verificação.

## Critérios

- Copiar com SQLite Backup API e verificar HMAC de cada revisão e SHA-256 do arquivo.
- Recusar banco retrocedido diante da âncora intacta.
- Recuperar em novo caminho e nunca sobrescrever banco ativo.
- Preservar testes existentes.
- Medir RPO em revisões e RTO por campanha controlada, sem generalizar resultados de CI ao N4020.

## Reavaliação

Rotação de chaves, uso multiusuário, resistência a comprometimento de conta ou exigência de tolerância a múltiplas falhas precisam de identidades distintas, armazenamento externo e âncoras write-once.
