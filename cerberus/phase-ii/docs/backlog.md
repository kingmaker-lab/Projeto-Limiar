# Backlog

| Prioridade | Entrega | Critério de aceite |
| --- | --- | --- |
| P0 | Abrir PR da FASE II | Branch derivada do histórico existente com documentação, código, testes e execução verde no GitHub Actions. |
| P1 | Recuperar perda do banco | Implementação experimental de snapshot + recuperação em caminho novo preparada; falta medir RPO/RTO sobre carga representativa e validar em outro equipamento. |
| P1 | Provar continuidade das revisões | Verificação experimental da linhagem diante de snapshot assinado, assumindo âncora fora do controle de escrita de quem altera o banco; ainda falta isolamento de permissões e teste adversarial externo. |
| P2 | Separar responsabilidades dos operadores | Aprovação e aplicação usam identidades distintas, com teste de rotação e revogação. |
