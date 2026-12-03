# Prometheus · checkpoint síncrono e incremental por fork no N4020

A unidade experimental é o par que recebe o mesmo calendário de falhas, tamanho de bloco e regime de I/O. O desfecho primário é a mediana de 15 ganhos pareados de vazão por célula. Uma execução termina com 48 blocos persistidos. Todos os bytes recuperados são conferidos depois da cronometragem.

## Protocolo da coleta

- Um único executável Linux C17 recebe a política por argumento. Ambos os braços escrevem o mesmo formato de deltas, confirmados com arquivo temporário, fsync, rename e fsync do diretório. O controle síncrono confirma a cada 8 blocos e na conclusão. A alternativa usa Young com MTBF de referência de 120 ms, mediana das últimas 100 escritas concluídas e um escritor assíncrono por vez. A calibração inicial comum grava e sincroniza um bloco antes do cronômetro. O MTBF é um parâmetro fixado para a política. Os calendários por progresso não estimam uma distribuição de falhas no tempo.
- A alternativa reutiliza o buffer a partir do deslocamento zero após cada fork. O filho enxerga o conteúdo anterior por CoW enquanto o pai calcula os próximos blocos. Ela aguarda o filho e grava sincronamente o delta restante antes de concluir. A guarda suprime oportunidades de checkpoint quando o tempo restante até 5 s é inferior ao P99 empírico (nearest-rank). O contador registra decisões de supressão por bloco. Inicialmente o quantil dispõe de apenas uma observação.
- C0 tem zero interrupções. Em C1 o supervisor interrompe no bloco 32. C2 usa 11, 25 e 38. C3 usa 20 e 43. São os tetos dos percentuais do protocolo sobre 48 blocos. Após concluir o bloco previsto, o trabalhador para antes de decidir o próximo checkpoint. O supervisor confirma a parada, envia SIGKILL ao grupo, recolhe os filhos e inicia a recuperação. Um escritor já em voo pode terminar até o sinal ser entregue. Os arquivos confirmados determinam o retrabalho efetivo.
- Blocos de 4, 64, 256 e 1024 KiB são gerados deterministicamente em RAM. Crescer o bloco aumenta também o trabalho de preenchimento e a cópia. O pai está na CPU 0 e o escritor na CPU 1. A carga auxiliar também roda na CPU 1.
- I0 designa ausência da carga auxiliar. I1 alterna leitura e escrita sequencial em slots de um arquivo aquecido de 4,8 MB. As escritas usam O_DSYNC. Cada período de 10 ms oferece 150.000 bytes, com alvo agregado de 15 MB/s decimais. Leituras podem ser atendidas pelo cache. A coleta registra bytes e duração da janela do auxiliar, que também cobre calibração e verificação. O cgroup do executor é somente leitura. A limitação nesta coleta ocorre em espaço de usuário. Atividade de outros processos continua possível.
- As 32 células aparecem uma vez em cada uma das 15 rodadas, em ordem embaralhada pela semente 30113009. Em cada célula 7 pares têm uma ordem e 8 a inversa. No total as duas ordens têm o mesmo peso. Antes de cada braço o executor relê o arquivo aquecido, aguarda 0,5 s e amostra temperatura, SwapFree, MemAvailable, Dirty e Writeback. A janela fixa é um controle de protocolo. Temperatura de equilíbrio, cache, swap e carga de sistema idênticos entre braços não são pressupostos.
- O tempo de parede inclui fork do trabalhador, retomada, leitura dos segmentos confirmados, commits, recomputação e encerramento. Exclui calibração comum, verificação integral final e limpeza. As métricas secundárias incluem o bloqueio em fork ou commit síncrono mais a espera final, tempo de recuperação, total de blocos computados, blocos perdidos por falha e custos individuais das gravações concluídas. O tempo de foreground instrumentado não abrange toda a interferência do filho na execução do pai.
- O protocolo registra contrastes do conjunto política + modo de escrita. Para atribuir ganhos separadamente ao fork ou ao intervalo adaptativo seriam necessários também os braços fixo-assíncrono e adaptativo-síncrono.

## Limiar e interpretação

Para cada par, o ganho é 100 × (tempo fixo / tempo adaptativo − 1). O total de trabalho validado é igual. O intervalo de 95% é percentil, com 10.000 reamostragens dos pares completos dentro da célula, para a mediana dos ganhos. Os intervalos são pontuais para as 32 comparações e pressupõem pares suficientemente independentes. Quinze pares não oferecem uma boa caracterização da cauda em cada célula.

O eixo de custo usa a mediana, por execução adaptativa, das durações dos commits assíncronos completos divididas pelo número de blocos no delta. A célula usa a mediana dessas estimativas e informa quantos braços forneceram uma escrita assíncrona completa. Essa medida é amortizada: inclui a parcela fixa por commit, e exclui escritas interrompidas. Um modelo de custo marginal exigiria estimar separadamente o intercepto e a inclinação da relação duração × quantidade. O custo observado é influenciado pela política e pelo host.

O relatório procura inversões de sinal entre tamanhos adjacentes da grade e sinaliza quando os dois intervalos estão inteiramente em lados opostos de zero. Quatro pontos discretos permitem delimitar faixas experimentais. Uma raiz única, monotonicidade, independência entre contenção e tamanho de bloco ou igualdade entre custo marginal e amortizado exigiriam evidência adicional. Com interferência próxima a zero, o sinal depende ainda do custo do fork, da persistência final e do retrabalho. O modelo não implica vitória automática do modo assíncrono.

## Reprodução

Execute a partir da raiz em um diretório novo no volume a medir. São necessários Linux, Python 3, um compilador C17 e acesso às CPUs 0 e 1.

```sh
python3 experiments/checkpoint/paired/run.py experiment-output --cooldown 0.5
python3 experiments/checkpoint/paired/analyze.py experiment-output
```

A retomada lê pares completos de pairs.jsonl, verifica a identidade do coletor e do executável-fonte e recusa duas campanhas concorrentes no mesmo diretório. Arquivos temporários, cache e auxiliares pertencem a cada execução. O analisador também lê pairs.jsonl.gz quando o arquivo descompactado está ausente.

### Por que o equilíbrio depende do calendário

Com trabalho útil comum W, escreva cada tempo como W + R + F + J + U. R é o retrabalho, F é bloqueio de checkpoint no caminho crítico, J cobre reinícios e leitura de recuperação e U agrega interferência e custos restantes. O ganho em segundos é a diferença fixo menos adaptativo dessas quatro parcelas. Quando F já mede a diferença do bloqueio entre braços, adicionar novamente o custo total dos checkpoints fixos conta a mesma economia duas vezes.

Sob a hipótese adicional de interferência linear, escreva T_adapt − T_fixo = −B + α × (M × c0 + L × c), com L igual à soma de blocos nos deltas, M o número de commits sobrepostos e B a vantagem líquida antes da interferência. Então c* = (B/α − M × c0)/L para α > 0 e L > 0. Essa expressão pressupõe B, α, M e L constantes perto do cruzamento. Um escritor ainda em voo na falha pode mudar tanto L quanto R. A fronteira observada na grade testa o efeito líquido sem precisar impor esses pressupostos.

O relatório também informa os ganhos nas duas ordens e o teste de sinais bilateral com correção de Holm para as 32 células. Os cruzamentos entre medianas de tamanhos adjacentes incluem uma interpolação linear local entre os dois pontos. Essa interpolação descreve os dados coletados. A grade não contém observações nos valores intermediários.
