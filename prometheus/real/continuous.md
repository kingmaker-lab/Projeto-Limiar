# Custo por bloco sob falhas contínuas

Pergunta: em qual faixa de custo a política conjunta passa a preservar mais blocos corretos do que a fixa no mesmo tempo? O critério exploratório é a mudança de sinal da mediana das diferenças pareadas de contagem persistida. O domínio do teste é um Celeron N4020, SQLite com synchronous=FULL em ext4, sete cronogramas e quatro intensidades de computação.

Execute `python3 continuous.py nova-pasta` no diretório deste relatório. O executor relê ciclicamente os 128 blocos de 32 KiB e grava cada resultado com um índice crescente. A política fixa confirma a cada oito blocos. A conjunta alterna trechos de 16 blocos com confirmações a cada dois ou oito. As passadas repetidas sobre cada lote aumentam a carga. A calibração usa seis lotes de oito e mede tempo de parede por bloco, com o arquivo no cache.

A janela dura 1,5 s. Os prazos de interrupção são sorteados com intervalos exponenciais a 20/s até o final da janela. Os oito tratamentos de cada rodada usam os mesmos prazos. O relógio inclui criação do processo, recuperação, computação e commits. Ao atingir o fim, o controlador encerra o executor e reabre o banco para verificar o prefixo persistido diante de uma referência independente. O CSV registra o atraso observado imediatamente antes do encerramento final e o número de interrupções efetivas durante a janela. A entrega dos sinais depende do escalonador. A morte final fica fora da contagem de falhas internas.

Em [runs.csv](continuous-n4020/runs.csv) estão os custos calibrados, os eventos efetivos e os blocos verificados por execução. Em [events.csv](continuous-n4020/events.csv) estão os prazos sorteados a partir da semente 301127. O conjunto anterior em block-cost.md usa rajadas finitas e tempo para concluir um arquivo inteiro. As métricas respondem a condições de operação diferentes.

## Resultados

Após a grade inicial, foram acrescentadas 256 e 384 passadas com os mesmos sete cronogramas. Para reproduzir a extensão, execute `python3 extend_cost.py outra-pasta`. As medições adicionais estão em [continuous-high/runs.csv](continuous-high/runs.csv). As 84 execuções somaram 2676 interrupções internas. Todos os prefixos recuperados passaram pela verificação. O atraso máximo registrado antes do encerramento final foi de 26,129 ms.

| Passadas | Calibração mediana (ms/bloco) | Fixa (blocos, mediana) | Conjunta (blocos, mediana) | Diferença pareada mediana (conjunta menos fixa) | Vitórias conjuntas |
|---:|---:|---:|---:|---:|---:|
| 1 | 0,061 | 408 | 216 | −240 | 0/7 |
| 32 | 2,848 | 240 | 138 | −102 | 0/7 |
| 64 | 3,850 | 64 | 70 | −6 | 2/7 |
| 128 | 11,128 | 32 | 48 | +8 | 4/7 |
| 256 | 22,187 | 8 | 16 | +12 | 6/7 |
| 384 | 26,933 | 0 | 6 | +6 | 7/7 |

A diferença é calculada antes da mediana. As calibrações variam entre rodadas e suas distribuições se sobrepõem. A primeira inversão do sinal ocorreu entre as configurações de 64 e 128 passadas. Os custos medianos de 3,85 e 11,13 ms situam essas configurações neste equipamento. A precisão de um ponto de corte ou de um intervalo estatístico exigiria outra coleta. A política conjunta sempre começa com lotes de dois, o que favorece o progresso inicial no pior regime. A maior carga teve mediana de apenas seis blocos persistidos com a conjunta. A conclusão é sobre janelas curtas iniciadas com banco vazio.
