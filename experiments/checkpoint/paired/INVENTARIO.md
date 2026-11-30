# Mapeamento da árvore de trabalho

Inventário de 30/11/2026, antes da publicação da campanha pareada. Foram comparadas 13 pontas de branches, incluindo o PR 9. A contagem exclui a própria campanha. Caminho e hash do blob Git precisam coincidir. Uma correspondência em qualquer branch conta uma única vez.

| Classificação | Arquivos |
| --- | ---: |
| Ignorados pelas regras do projeto | 52 |
| Mesmo caminho e mesmo conteúdo | 265 |
| Mesmo conteúdo sob o prefixo cerberus/phase-ii/ | 28 |
| Sem correspondência nos dois caminhos comparados | 20 |
| Total neste recorte | 365 |

A árvore local agrega módulos de diferentes branches. Para fontes de CERBERUS na raiz local, verificar primeiro o caminho relativo e depois cerberus/phase-ii/ seguido desse caminho. Isso também vale para models/, tests/, docs/, c-backup/, lua-policy/ e ruby-witness/ quando o conteúdo confirma a associação. A localização canônica no GitHub permanece a do módulo. Um README na raiz exige comparação de conteúdo antes de associá-lo a qualquer módulo.

Os 20 casos para revisão abrangem .gitignore, README.md, docs/history.md, um documento mobile, 14 fontes da Operação Polyglot, o workflow cerberus-phase-ii e o README de PULSE. A contagem anterior de 96 usava outro recorte de branches e comparava somente o caminho original. As regras de exclusão também cobrem agora os diretórios temporários e o lock da campanha.
