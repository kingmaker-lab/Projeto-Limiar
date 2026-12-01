# Prometheus · Agenda e persistência no N4020

O ensaio compara quatro combinações na mesma repetição e usa tempo de parede em milissegundos, incluindo falhas, recuperação e commit final. Uma diferença positiva significa que o segundo braço da comparação foi mais rápido. O teste histórico e seus resultados permanecem em ../paired.

| Braço | Disparo | Escrita intermediária |
| --- | --- | --- |
| FS | Fixo, a cada oito blocos | Síncrona |
| FA | Fixo, a cada oito blocos | Filho por fork |
| AS | Young com mediana móvel e guarda P99 | Síncrona |
| AA | Young com mediana móvel e guarda P99 | Filho por fork |

O controle FA espera o escritor anterior se ele ainda estiver ativo no próximo limite de oito blocos. O início lógico dos checkpoints segue a mesma regra que em FS. O instante de confirmação pode variar. AS e AA consultam as latências observadas no próprio braço. Seus intervalos efetivos podem, portanto, divergir. Todos persistem o delta final sincronamente.

## Coleta

O executável é compilado a partir da fonte C17 da campanha anterior, cuja identidade é verificada, e do patch desta fase. São 16 quartetos por condição, com quatro ordens de Williams, igualmente frequentes por célula. As posições e os predecessores imediatos estão balanceados. A ordem das células é embaralhada em cada rodada com semente 12012026. São 48 blocos por execução. O supervisor mata o grupo no progresso lógico predefinido e confere todo o conteúdo final.

O foco é o cenário sem gerador de I/O concorrente. A grade de falha única no bloco 32 inclui 4, 64, 128, 160, 192, 256 e 1024 KiB. Dois controles revisitam o adiamento em 4 KiB sem falhas e o retrabalho em 256 KiB com três falhas. Cada braço começa após 1,5 s de pausa. O sensor de pacote é descoberto por tipo x86_pkg_temp. A leitura por braço é preservada junto com os demais sensores e o estado de memória.

O trabalhador usa getrusage(RUSAGE_SELF) imediatamente antes de cada fork de persistência e ao recolher o escritor; também amostra antes de parar para a falha injetada. Os contadores cobrem a janela observável pelo pai, que pode incluir tempo entre a saída do filho e o waitpid. Essa contagem inclui faltas menores por outros motivos, inclusive primeiro acesso às páginas. Zero nos braços síncronos significa ausência de janela de fork instrumentada. Os contadores não abrangem o processo filho.

## Análise

Dentro de cada quarteto, calculam-se FS−FA e AS−AA para o mecanismo de escrita, FS−AS e FA−AA para a agenda, e FA+AS−FS−AA para a interação. O resumo por condição usa a mediana dos contrastes individuais com bootstrap percentil de 10.000 reamostragens de quartetos. O intervalo é pontual. A interação é calculada dentro de cada quarteto antes de agregar. Um efeito líquido negativo de fork pode decorrer de bloqueio, retrabalho, custo de processo, contenção ou combinação desses fatores.

A reprodução da coleta exige Linux com as CPUs 0 e 1 disponíveis, compilador C17, patch e sensor de pacote. Execute da raiz e forneça um diretório novo no volume de teste.

```sh
python3 experiments/checkpoint/factorial/collect.py nova-coleta
python3 experiments/checkpoint/factorial/analyze.py nova-coleta
```

faults.csv registra a correlação descritiva de Spearman entre faltas menores durante as janelas e tempo poupado frente ao braço síncrono correspondente, dentro de cada condição e agenda. Entram somente quartetos cujo braço assíncrono abriu ao menos um escritor. A contagem de faltas depende também do número de janelas e do volume de memória tocado. Essa associação não identifica uma penalidade causal por falta de página.

O contraste combinado FS−AA mede a inversão de sinal na grade densa. Para reproduzir as saídas publicadas a partir dos dados brutos, execute `make reproduce-prometheus-factorial` na raiz.

## Aplicação em sistemas

Para um pipeline que pode retomar por bloco, meça o tempo de persistência no caminho crítico e o trabalho perdido após uma interrupção. A mesma política pode economizar tempo de gravação e ampliar a distância até o último ponto recuperável. Registre também quanto trabalho o sistema pode perder dentro do seu contrato de recuperação.

Um gateway com eMMC, um banco com WAL ou um treinador que salva tensores em um nó preemptível precisa de calibração com o seu formato de estado, volume e padrão de interrupção. A grade de 128–192 KiB investiga uma hipótese gerada no N4020. O ensaio usa queda de processos com o kernel em funcionamento. Durabilidade sob perda de energia, desgaste físico de flash e custos específicos da serialização de tensores exigem medidas próprias.
