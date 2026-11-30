# Custo de um checkpoint intermediário · piloto 001

A hipótese é que confirmar quatro blocos no meio de uma tarefa de oito reduz o tempo até obter todos os resultados quando a recomputação evitada paga a transação extra. O lote de cálculo tem um bloco de 32 KiB nas duas políticas. Cada bloco produz um resultado PBKDF2-HMAC-SHA256 com um número fixo de iterações para aquela carga. O controle confirma no bloco 8. A alternativa confirma nos blocos 4 e 8. Ambas usam SQLite com synchronous=FULL.

Para repetir no Linux com Python 3 e SQLite, rode `python3 pilot.py nova-coleta` neste diretório. A pasta precisa ser nova e fica no volume em que o banco temporário será medido. A semente 301130 fixa as entradas e embaralha a ordem dos pares e das políticas. Cada combinação de carga e falha tem nove pares. No cenário com falha, o processo recebe SIGKILL após calcular e inserir o sexto bloco. Na retomada, o controle refaz seis blocos e a alternativa refaz dois. Mede-se o tempo da primeira partida até o término do último processo, incluindo recuperação e commits. Criação da tabela, calibração e comparação final com a referência ficam fora do cronômetro.

## Primeira coleta no Celeron N4020

Todos os 108 resultados finais passaram na comparação dos oito índices e valores com o cálculo em memória. A referência usa a mesma função de derivação. Cada diferença abaixo é o tempo com checkpoint extra menos o tempo do controle no par. A coluna de 10% pondera as médias condicionais por 0,9 e 0,1. Essa probabilidade é uma hipótese de operação.

| Iterações | Calibração mediana (ms/bloco) | Diferença média sem falha (ms/tarefa) | Diferença média com falha (ms/tarefa) | Estimativa para 10% (ms/tarefa) |
|---:|---:|---:|---:|---:|
| 100 | 0,117 | +22,07 | −2,25 | +19,64 |
| 10.000 | 8,208 | +49,17 | −45,17 | +39,74 |
| 60.000 | 36,507 | +116,31 | −221,11 | +82,57 |

Há nove pares por célula e a comparação agrega custos de CPU, escalonamento, commits e reinício. A falha tem posição fixa e o sistema operacional continua ligado. A diferença média sem falha variou substancialmente entre as cargas. O piloto não resolve um limiar contínuo de custo. Os dados brutos estão em [runs.csv](pilot-001/runs.csv).
