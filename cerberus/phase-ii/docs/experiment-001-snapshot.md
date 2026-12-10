# LIMIAR × CERBERUS | EXP-CER-II-001

## Hipótese

Um snapshot produzido pela API SQLite Backup com manifesto HMAC autenticado preserva um ponto de recuperação coerente. Uma âncora armazenada sob controle de escrita independente permite detectar retrocesso para geração anterior sem consultar um serviço de rede.

## Ambiente e variáveis

- Entrada: revisões sintéticas da política maintenance/max_connections.
- Tratamento: snapshot SQLite com geração, SHA-256 e MAC.
- Falhas: perda do banco original, substituição por versão antiga válida, adulteração de arquivo, manifesto alterado, destino já existente, histórico corrompido.
- Observáveis: geração salva, geração atual, integridade, geração recuperada, RPO em gerações e RTO a medir.
- Execução: Python padrão e SQLite; nenhuma operação de rede.

## Testes

Executar na pasta cerberus/phase-ii:

    python3 -m unittest discover -s tests -v

Exemplo de CLI com chave privada e banco já inicializado:

    python3 -m cerberus.snapshot --key operator.key --db state.sqlite create checkpoint-001
    python3 -m cerberus.snapshot --key operator.key --db state.sqlite verify checkpoint-001
    python3 -m cerberus.snapshot --key operator.key --db state.sqlite anchor checkpoint-001
    python3 -m cerberus.snapshot --key operator.key --db state.sqlite recover checkpoint-001 recovered.sqlite

Pré-requisito: chave criada por keygen, banco criado por init. Nunca sobrescrever banco existente; o comando recover recusa explicitamente essa operação. Não executar com dados reais sem política de proteção do backup e da chave.

## Critérios de aceite

1. Snapshot verificado permite recuperar mesmo após excluir o banco ativo.
2. Revisões legítimas posteriores preservam a continuidade diante de uma âncora anterior.
3. Retorno a banco antigo válido é detectado se a âncora não for alterada.
4. Corrupção histórica, adulteração do backup e reescrita do manifesto são recusadas.
5. CI reproduz a suíte sem dependências Python externas.
6. Nenhuma alteração no Worker Cerberus nem no portal público do Limiar.

## Validade

A execução automatizada demonstra lógica de recuperação em ambiente sintético, não prova segurança perante comprometimento da mesma identidade de escrita e não determina RTO para hardware N4020. Medições reais precisam de dados, metodologia e relatórios versionados.

Veja ADR 003 para o modelo de confiança.
