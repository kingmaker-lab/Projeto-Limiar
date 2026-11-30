# Prometheus · Custo de recomputação

Hipótese exploratória de nível II. Aumentar o trabalho por bloco pode fazer os checkpoints mais frequentes terminarem o arquivo em menos tempo. A medida principal é o tempo até obter os 128 blocos corretos, verificados por índice e digest depois de parar o relógio. Cada par executa a mesma entrada e o mesmo cronograma. A unidade de comparação é a diferença entre os dois tempos do par.

Para reproduzir no Linux, execute `python3 block_cost.py outra-coleta` neste diretório com Python 3, SQLite e um compilador C. Coloque a pasta de saída no volume cuja persistência deseja medir. O executor usa o núcleo C, o mesmo controlador de recuperação e os sete cronogramas anteriores de 20 falhas/s, com até 16 eventos por rajada. Cada carga tem o seu próprio controle sem falhas. A ordem das condições e das políticas é embaralhada por rodada.

A variável experimental é o número de passadas completas de leitura e FNV-1a por lote. Cada passada relê os mesmos blocos pelo cache do sistema. A última produz o resultado gravado em SQLite com synchronous=FULL. O custo calibrado inclui a leitura e a chamada ao núcleo, medido com oito blocos antes de cada par. O lote fixo confirma oito blocos de cada vez. A política conjunta alterna entre dois e oito blocos a cada trecho de 16. O contador de blocos repetidos cobre somente lotes que terminaram todas as passadas antes da interrupção. O tempo de parede inclui também o trabalho interrompido a meio lote.

## Coleta no Celeron N4020

84 execuções com todas as saídas corretas, 608 interrupções efetivas, sete pares por condição. Diferença positiva significa que a política conjunta demorou mais. Cada diferença foi calculada dentro do respectivo par antes de tomar a mediana.

| Passadas | Falhas/s na rajada | Custo mediano calibrado (ms/bloco) | Mediana conjunta menos fixa (ms/arquivo) | Vitórias da conjunta |
|---:|---:|---:|---:|---:|
| 1 | 0 | 0,060 | +323 | 0/7 |
| 1 | 20 | 0,059 | +492 | 0/7 |
| 32 | 0 | 2,181 | +323 | 0/7 |
| 32 | 20 | 2,310 | +147 | 2/7 |
| 128 | 0 | 7,507 | +213 | 2/7 |
| 128 | 20 | 8,205 | +171 | 3/7 |

Com 128 passadas e falhas, as diferenças por par em milissegundos foram −230, −343, +574, +171, +1857, −16 e +558. A maior carga produziu vitórias pontuais também no controle sem falhas. Assim, até o maior custo medido, a coleta não estabeleceu um limiar de vantagem mediana. Uma rajada limitada pode acabar antes de o executor completar o arquivo, deixando o restante da tarefa exposto somente ao custo dos commits.
