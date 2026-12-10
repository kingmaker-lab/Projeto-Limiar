# Backlog

| Prioridade | Entrega | Critério de aceite |
| --- | --- | --- |
| P0 | Abrir PR da FASE II | Branch derivada do histórico existente com documentação, código, testes e execução verde no GitHub Actions. |
| P1 | Recuperar perda do banco | Implementação experimental de snapshot + recuperação em caminho novo preparada; falta medir RPO/RTO sobre carga representativa e validar em outro equipamento. |
| P1 | Provar continuidade das revisões | Verificação experimental da linhagem diante de snapshot assinado, assumindo âncora fora do controle de escrita de quem altera o banco; ainda falta isolamento de permissões e teste adversarial externo. |
| P2 | Separar responsabilidades dos operadores | Aprovação e aplicação usam identidades distintas, com teste de rotação e revogação. |

## 10/12/2026 · Custo da recuperação

- EXP-CER-II-002: runner, políticas, relatórios JSON/CSV e smoke de CI introduzidos em branch de pesquisa; comparar RPO em revisões/minutos virtuais e RTO proxy de serviço.
- Pendente: coleta piloto no Celeron N4020, estabilização de ambiente e limiares p95, campanha com 30 repetições, estimativa econômica com taxas de falha externas.
- Não usar os resultados funcionais do CI para afirmar vantagem de CPU, I/O ou latência no N4020.
