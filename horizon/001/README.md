# Horizon 001 — piloto físico de entrega local

O [replay sintético anterior](https://github.com/kingmaker-lab/Projeto-Limiar/blob/c6837925df45b7d9300e7f740fb7045e86c3d655/horizon/001/README.md) validou as regras de cobertura com um relógio virtual. Este ensaio verifica se um protocolo mínimo consegue distinguir silêncio de ausência de confirmação usando processos separados e um relógio real. Os marcadores têm apenas identificadores sequenciais e não representam ameaças.

## Reproduzir

Em Linux, com Python 3 e sem bibliotecas externas, execute da raiz:

```sh
python3 -B horizon/001/pilot_ipc.py --self-test
python3 -B horizon/001/pilot_ipc.py
```

O emissor registra o instante imediatamente anterior à escrita no pipe, em um registro privado que o observador não recebe. O observador anota o instante logo após sua própria leitura; os dois usam o mesmo relógio monotônico do host. O supervisor fixa o corte antes de iniciar os processos, aplica-o retrospectivamente aos instantes de chegada e só depois reconcilia os registros. O marcador interno de término do transporte não conta como confirmação de cobertura.

Três repetições, cada qual com uma janela de 24 eventos espaçados em 12 ms, uma janela sem eventos com confirmação explícita de contagem zero e um controle sem eventos e sem confirmação. O fechamento é agendado 12 ms após o último instante planejado de emissão, e o corte é fixado 45 ms após o fechamento planejado. Nas janelas vazias, os valores são relativos ao início. Eventos atrasados, ausentes e duplicados são contados separadamente. Atraso de agendamento do emissor não é latência de entrega. A medição inclui agendamento dos processos e o registro de emissão, não só o pipe. O tempo de CPU dos dois processos auxiliares é exploratório e exclui o supervisor e o lançamento dos processos.

## Resultado

[Resultados por janela](evidence/n4020-2026-12-14.json): Debian 13 e Intel Celeron N4020, Python 3.13.5, sem carga induzida, sem isolar a carga de fundo. Os seis testes de contrato passaram em execução isolada e também no host físico. Foram entregues 72 de 72 marcadores até o corte, sem atrasos além do corte, ausências ou duplicação. As três janelas de silêncio confirmado ficaram completas; as três sem confirmação ficaram indeterminadas. As medianas de latência nas janelas com tráfego foram 267,3 µs, 265,4 µs e 156,2 µs; o maior valor observado foi 3,1465 ms.

A amostra é exploratória. Este resultado verifica o caminho local artificial, não cobertura de coletores reais, detecção de ameaças, comportamento sob contenção ou uma meta de latência. O próximo ensaio é uma comparação pareada do mesmo caminho, com regra de parada e carga benigna controlada pré-definidas.
