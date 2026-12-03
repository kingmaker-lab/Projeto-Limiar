# Resultado · Prometheus no N4020

Campanha concluída em 30/11/2026 sobre NVMe/ext4. Os 480 pares produziram 960 execuções, 1.440 interrupções efetivas do grupo de trabalho e 46.080 blocos finais conferidos. A ordem foi fixa primeiro em 240 pares e adaptativa primeiro nos outros 240.

## Ganho mediano de vazão

Percentual pareado em relação ao controle fixo. Entre colchetes está o intervalo de 95% pontual por bootstrap. I0 e I1 designam, respectivamente, ausência e presença do gerador de I/O concorrente.

| Calendário | I/O | 4 KiB | 64 KiB | 256 KiB | 1024 KiB |
| --- | --- | ---: | ---: | ---: | ---: |
| C0 | I0 | +101,0% [+72,1, +156,3] | +86,9% [+44,4, +268,1] | +26,3% [+4,9, +33,8] | +8,7% [-22,9, +31,5] |
| C0 | I1 | +117,5% [-18,4, +208,7] | +93,1% [+59,3, +109,5] | +29,7% [+13,4, +52,5] | -2,4% [-19,1, +31,3] |
| C1 | I0 | +49,9% [+14,2, +66,6] | +23,6% [-3,0, +27,4] | -24,9% [-37,7, +5,2] | -18,4% [-25,7, -8,2] |
| C1 | I1 | +55,0% [+19,3, +89,6] | +27,8% [-17,1, +83,0] | +24,4% [-7,2, +37,4] | -16,9% [-38,5, +10,3] |
| C2 | I0 | -13,0% [-30,4, +0,8] | -10,1% [-21,5, +0,9] | -19,3% [-24,4, -14,9] | -15,5% [-46,8, +3,5] |
| C2 | I1 | +14,2% [-7,3, +44,3] | -11,8% [-20,6, +27,5] | -18,7% [-31,8, +9,1] | -4,0% [-25,0, +21,2] |
| C3 | I0 | +9,4% [-9,2, +47,5] | -11,9% [-18,0, +42,3] | -9,4% [-21,9, +1,5] | -33,6% [-46,1, -27,8] |
| C3 | I1 | +5,5% [-12,2, +20,9] | +2,0% [-31,4, +27,5] | +9,4% [-25,5, +26,9] | -23,7% [-34,7, -2,8] |

## O mecanismo observado

Em C0/I0 a mediana do ganho chegou a +101,0% com blocos de 4 KiB. Em 11 desses 15 braços adaptativos não houve nenhum commit assíncrono. Como C0 não contém interrupções, esses 11 braços chegaram à gravação final sem disparar o fork de escrita. O controle fez seis commits síncronos. Esse contraste mede o benefício de adiar commits e, nas execuções em que o escritor atuou, o efeito combinado de adiar e sobrepor I/O. O teste de sinais bilateral para a direção do ganho em C0/I0/4 KiB resultou em p ajustado de 0,030 por Holm nas 32 células.

Sob C2/I0 com 256 KiB, a alternativa poupou 32,8 ms de bloqueio instrumentado no pai por par (mediana), mas precisou recalcular 64 blocos adicionais por par (mediana). Perdeu em 14 dos 15 pares. Em C1/I0 com 1024 KiB perdeu nos 15 pares, com 24 blocos adicionais recalculados e mediana de ganho de −18,4%. O benefício de liberar o pai para calcular teve um custo mensurável na distância até o último checkpoint confirmado.

## Faixas de cruzamento

A grade produziu seis inversões entre as medianas de células adjacentes. Em todas as seis, pelo menos um dos intervalos pontuais de 95% incluiu zero. Em C1/I0 os extremos de 4 e 1024 KiB sustentam direções opostas, enquanto as células intermediárias de 64 e 256 KiB não localizam com precisão a transição. O custo no eixo horizontal só existe para execuções com commit assíncrono concluído: em C1/I0 contribuíram 6 de 15 braços com 64 KiB e 11 de 15 com 256 KiB. Interpolar entre essas medianas produz uma hipótese de refinamento, sem identificar uma constante física do disco.

| Calendário | I/O | Tamanhos adjacentes (KiB) | Custo observado nas pontas (ms/bloco) | Interpolação exploratória (KiB, ms/bloco) |
| --- | --- | --- | --- | --- |
| C0 | I1 | 256–1024 | 2,34 → 9,41 | 967,51 KiB, 8,89 ms/bloco |
| C1 | I0 | 64–256 | 0,62 → 2,65 | 157,44 KiB, 1,61 ms/bloco |
| C1 | I1 | 256–1024 | 2,69 → 11,29 | 709,07 KiB, 7,76 ms/bloco |
| C2 | I1 | 4–64 | 0,51 → 0,82 | 36,69 KiB, 0,68 ms/bloco |
| C3 | I0 | 4–64 | 0,31 → 0,94 | 30,57 KiB, 0,59 ms/bloco |
| C3 | I1 | 256–1024 | 2,45 → 5,51 | 474,56 KiB, 3,32 ms/bloco |

## Condições da máquina e prazo

O sensor x86_pkg_temp registrou 58–94 °C no início das execuções, com mediana de 86 °C. O gerador de I/O atingiu mediana de 12,15 MB/s e faixa de 0,71–14,52 MB/s na janela monitorada, com alvo de 15 MB/s de tráfego agregado. A carga efetiva variou entre execuções. O registro térmico não identifica, por si só, a presença ou a ausência de throttling.

As 960 execuções terminaram com dados íntegros. Três braços adaptativos ultrapassaram o prazo de 5 s e o contador de supressões pelo P99 ficou em zero. O P99 é consultado apenas quando existe oportunidade de iniciar um checkpoint intermediário. O teste não demonstrou proteção contra atraso na gravação final ou espera pelo escritor.

[Dados brutos compactados](pairs.jsonl.gz) · [32 células com métricas secundárias e análise de ordem](cells.csv) · [Cruzamentos](crossings.json) · [Diagnóstico ambiental](diagnostics.json) · [Plataforma e hashes do coletor](platform.json) · [Gráfico vetorial](gain.svg)

Para recalcular o CSV, os cruzamentos, os diagnósticos e o gráfico a partir dos dados publicados e comparar os resultados byte a byte, execute `make reproduce-prometheus-paired` na raiz.
