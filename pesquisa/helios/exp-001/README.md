# Hélios EXP-001 · continuidade durante a recuperação

Piloto independente inspirado em [Cerberus EXP-002](https://github.com/kingmaker-lab/Projeto-Limiar/pull/18). Linux, Celeron N4020 (2 núcleos), ext4 em NVMe, Python 3.13.5, SQLite 3.46.1. Sem isolamento de outros aplicativos. Execute em diretório gravável, sem -O.

```sh
python3 bench.py nova.jsonl
python3 analyze.py nova.jsonl
python3 analyze.py final.jsonl
```

Quatro blocos com ordem balanceada. Cada caso ocupa cada posição uma vez. Cada rodada dura cerca de 2 s de carga após o consumidor sinalizar prontidão. Um laço no produtor agenda 100 eventos/s e 1.000 consultas/s em tempos fixos, começando em zero. A consulta independente lê um preço em outro SQLite em memória. Latência desde o horário agendado até a resposta, incluindo atraso do laço e criação síncrona do novo processo. Sem rede ou cliente externo.

FIFO em RAM, uma entrega em voo. Consumidor em processo separado, SQLite WAL com synchronous FULL. A proteção é a unicidade do ID no próprio efeito. No evento 61 o consumidor registra o instante após commit, envia apenas um marcador de instrumentação e encerra com código 71 antes do ACK. O produtor mantém o item, espera 250 ms desde o marcador, inicia outro processo e reenvia a cabeça da fila. O controle usa o mesmo SQL sem unicidade. Conferência final pelo par ID e conteúdo. Não cobre efeitos externos, queda do produtor, perda de energia ou carga sustentada.

## Como ler os dados

Cada linha de final.jsonl é uma rodada. Instantes em segundos relativos ao início da carga. reads, arrivals e acks seguem a ordem de emissão. Os três intervalos terminam no primeiro ACK que deixa a fila vazia sem chegadas vencidas. total começa no marcador, restart no início do relançamento e drain na prontidão. queue inclui o item em voo no relançamento. O controle usa os mesmos índices de leitura por bloco e proteção. p95 por posto mais próximo superior em ms. O analisador exige pelo menos 100 amostras por janela e valida o padrão esperado de reentrega.

Em summary.txt, primeira coluna 0 sem proteção ou 1 com proteção. Para recursos, o segundo número indica falha (1) ou controle (0). Seguem mediana e quatro observações na ordem dos blocos. Deltas calculados antes da mediana. paired compara proteção ligada menos desligada sem falha. CPU em ms de usuário + sistema do produtor e filhos, incluindo preparação e encerramento do consumidor, antes da auditoria. RSS máximo em KiB separado por papel (máximo entre filhos), sem soma dos picos. Quatro pares não demonstram equivalência nem permitem extrapolar para produção.

## Resultado parcial no N4020

Nos 4 blocos, o efeito 61 duplicou apenas com falha sem proteção. Nenhuma perda. Com proteção, 26 itens pendentes ao relançar, 539,4 ms da interrupção até fila vazia, incluindo 250 ms programados. Após prontidão, 198,6 ms de drenagem. Nessa última fase, o p95 subiu nos quatro pares (+0,033 ms na mediana, +1,244 ms no pior par). Na janela total subiu em três pares. Sem falha, o custo pareado mediano foi +23,9 ms de CPU, +42 KiB no produtor e −108 KiB no consumidor. A variação de CPU entre pares impede atribuir um custo fixo à proteção. Próxima hipótese para teste independente: limitar a taxa de reentregas reduz a piora do p95 em troca de uma drenagem mais longa.
