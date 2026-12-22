# EXP-001 · A proteção evitou duplicações nas três campanhas

22/12/2026 · Repetição local no N4020 · Python 3.13.5 · SQLite 3.46.1

Em 48 rodadas no mesmo Celeron N4020, o consumidor interrompido repetiu o efeito 61 nas 12 falhas sem proteção. Nas 12 falhas protegidas, nenhuma duplicação. Não houve perdas entre os 9.600 eventos. As 96 mil consultas locais compartilham as mesmas rodadas.

| Indicador | Piloto | Rep. 1 | Rep. 2 |
|---|---:|---:|---:|
| Duplicações sem proteção | 4 | 4 | 4 |
| Duplicações com proteção | 0 | 0 | 0 |
| Fora da janela | 0/8 | 2/8 | 0/8 |
| Recuperação (ms) | 539,389 | 763,212 | 743,375 |
| Drenagem (ms) | 198,553 | 360,597 | 336,525 |
| Δ CPU (ms) | 23,899 | 20,599 | 4,616 |

Os tempos de recuperação e drenagem são medianas de quatro falhas protegidas por campanha. Δ CPU mede o custo mediano pareado da proteção sem falha. A janela termina 1,99 s após o início da carga. Se a fila esvazia mais tarde, parte da recuperação ocorre sem novas chegadas.

Os cálculos do piloto coincidiram exatamente com o resumo publicado. A primeira repetição excedeu a janela nos blocos 1 com proteção (2,678 s) e 2 sem proteção (3,276 s). O analisador original rejeitou essa campanha. A segunda passou integralmente. Na drenagem protegida, a mediana das diferenças de p95 foi +0,033 ms no piloto (4 pares), +0,980 ms na primeira repetição (3 pares válidos) e −0,329 ms na segunda (4 pares). O efeito na latência permanece inconclusivo. A integridade se repetiu para a falha após o commit e antes da confirmação. Outra máquina, falha do produtor, rede e carga sustentada ainda precisam de testes.

## Como verificar

A partir de pesquisa/helios/exp-001 em Linux com Python 3, sem -O, execute:

```sh
sha256sum -c SHA256SUMS
sha256sum -c replica/SHA256SUMS
python3 -B analyze.py final.jsonl | diff - summary.txt
python3 -B replica/verify.py | diff - replica/audit.txt
```

Para gerar uma nova campanha em diretório limpo, sem sobrescrever as evidências:

```sh
mkdir -p nova/replica
cp bench.py analyze.py nova/
cp replica/repeat.py replica/verify.py nova/replica/
cd nova
python3 -B replica/repeat.py > replica/thermal.log && python3 -B replica/verify.py replica/repeat.jsonl
python3 -B analyze.py replica/repeat.jsonl
```

O executor usa os sensores Linux TCPU ou x86_pkg_temp do N4020. Requer pelo menos um deles. Aguarda temperatura ≤79 °C antes de iniciar cada caso, com limite de 90 segundos de espera por tentativa. Amostra aproximadamente a cada 100 ms e encerra a tentativa ao observar ≥85 °C. O log registra bloco, caso DF, pico amostrado e código de saída. Um pico entre amostras pode passar despercebido. O piloto anterior não tinha esse monitor no executor. A ordem balanceada e o código da bancada foram preservados.

O analisador original rejeita a campanha inteira se qualquer janela exceder o limite. A auditoria separada recalcula as medianas, o p95 por seleção de postos e a contagem de efeitos a partir dos registros. Nenhuma alteração em bench.py ou analyze.py. Não se espera identidade de tempos em novas execuções. Para repetir em outro ambiente, documentar CPU, sensores, sistema de arquivos, versões e carga concorrente.

[Modelos das oito frentes e critérios de validação](modelos.md) · [Auditoria por bloco](audit.txt) · [Piloto original](../README.md)
