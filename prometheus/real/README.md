# Prometheus · Ensaios locais com blocos de arquivo

Executado em Debian 13, x86-64, Celeron N4020, com arquivos temporários no volume ext4 da pasta de resultados. Para repetir em uma nova pasta a partir deste diretório:

```sh
python3 bench.py nova-coleta
```

O núcleo C lê blocos de 32 KiB com pread e calcula FNV-1a. O controlador Python confere cada lote com uma implementação independente. A entrada determinística tem 4 MiB e é relida ciclicamente. O cache de páginas fica ativo. O ensaio mede processamento local com prazos impostos. Cada tentativa começa logo após o registro da anterior, sem espera até o fim da janela.

## Adaptação e histórico

A mediana de 128 medições de oito blocos definiu a unidade de 54.200 ns por bloco. Cada tentativa teve prazo de quatro ou doze unidades. Uma troca exigiu processar dois blocos adicionais, com mediana de 118.462 ns de preparação nos eventos de troca. A seleção da estratégia ocorre fora do cronômetro. O relógio inclui preparação e execução do lote. Todos os hashes são conferidos após a cronometragem. Uma tentativa atrasada perde o lote inteiro e repete o trecho na próxima janela.

São sete rodadas com ordem embaralhada das combinações de carga e política. Cada teste periódico começa a frio e contém quatro ciclos. Em windows.csv, cada linha é uma tentativa. Somar valid_blocks por rodada mede trabalho correto no prazo. Dividir essa soma pela soma de elapsed_ns em segundos mede a taxa no trecho cronometrado. As duas medidas respondem a perguntas diferentes.

Para R=9,10,11, a mediana da diferença pareada de blocos (atrasada menos fixa de oito) foi +4,+18,+24. As vitórias foram 4/7, 6/7 e 5/7. A previsão ideal (-,0,+) supõe custo aditivo constante e regime estacionário. Aqui o custo consome tempo do prazo, cada rodada inclui a partida e os tempos variam com o host.

O treinamento usa o orçamento modal condicionado à observação de duas janelas atrás. As três sequências sintéticas de treino favorecem inverter a observação. A política fica congelada durante os ensaios. R=2 revisita um padrão de treino em um traço mais curto. O traço irregular e os regimes longos avaliam transferência.

## Recuperação e coordenação

O processo filho grava os hashes e seus índices em SQLite com synchronous=FULL. Ele recebe SIGKILL imediatamente antes ou depois de um commit nos blocos 8, 16, 24 ou 72. O processo pai reabre a base, mede o prefixo persistido, retoma o serviço e compara todos os 128 pares de índice e digest com a referência. O sistema operacional continua ligado.

Em recovery.csv, elapsed_ns abrange criação do processo, trabalho inicial, falha, reabertura e conclusão. Cada combinação foi executada uma vez. As políticas foram executadas em ordem fixa. Os tempos são descritivos. O lote variável alterna entre 2 e 8 em trechos de 16 blocos. O checkpoint variável solicita confirmação a cada 2 ou 8 blocos nos mesmos regimes. Só é possível confirmar um lote terminado. Por isso a política de checkpoint variável com lote fixo de oito tem a mesma granularidade efetiva da fixa.

As 32 saídas recuperadas coincidiram com a referência. Antes do commit, o controle fixo refez oito blocos nos quatro cortes. A política conjunta refez 2, 2, 8 e 2. Após o commit, todas refizeram zero. A mediana de tempo total foi 231 ms com política fixa e 551 ms com política conjunta nos oito cortes/fases de cada uma. A comparação mede um perfil específico de falhas e não determina o intervalo ótimo.

A medição entre x86 e ARM exige um segundo executor acessível, identidade de hardware confirmada e comparação ponta a ponta com a mesma entrada.

## Frequência das falhas e vazão após recuperação

Executar neste diretório com `python3 failure_rate.py nova-coleta-taxas`. A coleta rates-n4020 contém os 35 cronogramas pareados (incluindo sete vazios), os 70 resultados e a semente 301126 está no programa. A ordem das taxas e das políticas é embaralhada. A variável principal é 128 blocos corretos divididos pelo tempo de parede desde a primeira partida até a saída final do processo, incluindo mortes, reinícios e commits. A verificação independente de todos os índices e hashes ocorre depois do cronômetro.

Cada cronograma tem até 16 interrupções em instantes absolutos sorteados com intervalos exponenciais. A taxa designa a intensidade durante a rajada. Depois do último evento o executor pode terminar. Um processo que termina cedo deixa de receber eventos. A granularidade de entrega depende do escalonador e mortes agendadas durante reinícios podem ser entregues após a partida seguinte. schedule.csv contém prazos planejados. runs.csv registra mortes efetivas. O contador de retrabalho observa lotes já calculados e contabilizados antes da morte, sem capturar cálculo parcial dentro do núcleo C.

| Intensidade nominal (falhas/s) | Fixa (blocos/s) | Conjunta (blocos/s) | Mortes fixa/conjunta | Blocos repetidos fixa/conjunta |
|---:|---:|---:|---:|---:|
| 0 | 451 | 211 | 0/0 | 0/0 |
| 5 | 397 | 183 | 10/17 | 80/64 |
| 20 | 301 | 141 | 58/101 | 272/166 |
| 50 | 208 | 143 | 111/112 | 280/140 |
| 100 | 271 | 173 | 112/112 | 272/66 |

Vazões são medianas de sete execuções. Mortes e retrabalho são somas. A política fixa concluiu mais rapidamente em cada um dos 35 pares. Todos os 128 blocos corresponderam à referência nas 70 execuções. A política conjunta faz 40 commits para concluir o arquivo sem falhas, contra 16 da fixa. A rajada limitada termina, em média, mais cedo a 100 falhas/s do que a 50. Esta coleta não estima a vazão sob falhas contínuas nem estabelece um limiar fora das intensidades testadas.
