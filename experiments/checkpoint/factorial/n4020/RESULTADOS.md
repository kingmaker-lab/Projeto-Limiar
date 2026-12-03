# Prometheus · Resultado do fatorial no Celeron N4020

Em 144 quartetos balanceados, 576 execuções conferiram 27.648 blocos finais após 640 interrupções. A agenda e o mecanismo de escrita produziram efeitos diferentes. Sem falhas e com 4 KiB, trocar apenas a agenda, mantendo a escrita síncrona, economizou 30,6 ms (IC 95% pontual de 13,7 a 36,4 ms). Mantendo a agenda fixa, usar o escritor filho economizou 7,3 ms, com intervalo de −0,5 a +18,7 ms. Na agenda adaptativa, habilitar a escrita assíncrona custou 3,2 ms (1,1 a 18,3 ms). Em 9 dos 16 braços adaptativos assíncronos dessa célula nenhum escritor foi disparado. Os contrastes medem o efeito de selecionar a política ao iniciar a execução.

## Falha única no bloco 32 de 48

Valores são medianas dos milissegundos poupados dentro de cada quarteto. Positivo favorece a segunda configuração de cada comparação. A interação é FA + AS − FS − AA, calculada antes de agregar. Cada célula contém 16 quartetos.

| Bloco | Fork com agenda fixa | Fork com agenda adaptativa | Agenda adaptativa com escrita síncrona | Interação | Ganho combinado FS−AA [IC 95%] |
| --- | ---: | ---: | ---: | ---: | ---: |
| 4 KiB | +8,0 | −11,3 | +22,1 | −6,6 | +21,2 [−18,3 a +51,3] |
| 64 KiB | +1,1 | −8,8 | +19,1 | −9,8 | +16,0 [+8,1 a +25,5] |
| 128 KiB | +4,4 | −12,5 | +25,6 | −25,4 | +14,4 [−2,3 a +36,5] |
| 160 KiB | −0,7 | −1,1 | +16,4 | −5,9 | +4,1 [+0,3 a +15,5] |
| 192 KiB | −12,7 | +11,3 | +2,7 | +35,5 | +1,9 [−8,2 a +11,7] |
| 256 KiB | −6,0 | +3,6 | +12,8 | +2,1 | +9,5 [+5,4 a +16,1] |
| 1 MiB | −11,3 | −52,2 | +15,4 | −46,6 | −10,1 [−54,2 a +63,6] |

O empate sugerido a 157 KiB na coleta pareada anterior não se reproduziu na grade densa. A mediana combinada permaneceu positiva em 128, 160, 192 e 256 KiB. Tornou-se negativa em 1 MiB, com intervalo incluindo zero. Esta coleta compara diferenças de tempo pareadas; alterações de magnitude frente às porcentagens históricas exigem atenção à escala e às condições da máquina.

A 192 KiB, o fork custou 12,7 ms sob agenda fixa e poupou 11,3 ms sob agenda adaptativa. A interação por quarteto foi +35,5 ms [3,0 a 63,5]. Os intervalos são pontuais e o estudo considera vários contrastes. Para os intervalos de todos os efeitos e os resultados por braço, consulte [contrasts.csv](contrasts.csv) e [arms.csv](arms.csv).

## Três falhas com blocos de 256 KiB

Mantendo o intervalo fixo de oito blocos, passar à escrita assíncrona custou 85,9 ms [16,8 a 177,7]. A mediana de blocos refeitos foi 10 no fixo síncrono e 30 no fixo assíncrono. Uma mesma cadência de disparo admite exposições à falha diferentes porque o ponto durável avança somente após confirmação. O combinado custou 13,8 ms [1,9 a 39,3] frente ao fixo síncrono.

## Memória e limites

Foram 951 forks de persistência, 483.698 faltas menores e zero faltas maiores nas janelas do pai instrumentadas. Na falha única em 1 MiB, o fork sob agenda adaptativa custou 52,2 ms [5,1 a 212,6]. A correlação de Spearman entre faltas menores e tempo poupado nesse braço foi +0,178 (16 quartetos). Os dados não sustentam atribuir a penalidade especificamente à cópia de páginas. A temperatura inicial do pacote abrangeu 67–100 °C (mediana de 79 °C), mesmo com pausa de 1,5 s. A temperatura por braço está disponível para análises de sensibilidade; a coleta não mediu frequência efetiva nem confirmou throttling.

[Dados brutos](quartets.jsonl.gz) · [Contadores e temperatura por execução](diagnostics.json) · [Associações por célula](faults.csv) · [Plataforma](platform.json) · [Protocolo](../README.md)

Reprodução da análise na raiz do repositório: `make reproduce-prometheus-factorial`.
