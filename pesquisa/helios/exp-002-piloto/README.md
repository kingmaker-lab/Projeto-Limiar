# Hélios EXP-002 • O que custa limitar a drenagem da fila?

**1º de janeiro de 2027 · Piloto exploratório em nuvem · Projeto Limiar**

**Decisão provisória.** Manter o despacho livre como referência e repetir o teto de 150 tentativas/s no N4020. Esse teto prolongou a drenagem em 584 ms na mediana pareada. O sinal de melhora no p95 foi pequeno, sensível ao ajuste pelo controle e medido em uma janela que também inclui serviço normal. O piloto não sustenta uma troca de política.

## O que medimos

No piloto, seis blocos completos com seis rodadas protegidas cada. Cada bloco cruzou três políticas e duas condições de falha. O consumidor caiu 18 vezes após gravar o efeito 61 e antes de confirmar a entrega. Em cada queda, o produtor reenviou apenas o evento 61. Os 14.400 eventos produzidos resultaram em 14.400 efeitos esperados, com zero perdas, duplicações ou conteúdos inesperados. As 144.000 consultas de preço tiveram resposta correta. Um controle positivo separado, sem proteção, duplicou apenas o efeito 61. O teste funcional anterior está arquivado à parte.

| Política | Até prontidão | Drenagem | Recuperação total | p95 com falha¹ | Δ p95 pareado¹ |
|---|---:|---:|---:|---:|---:|
| Livre | 293,20 ms | 6,55 ms | 299,73 ms | 104,01 µs | +9,32 µs |
| Até 200/s | 294,74 ms | 297,24 ms | 591,80 ms | 105,06 µs | +4,25 µs |
| Até 150/s | 292,70 ms | 590,54 ms | 883,23 ms | 100,70 µs | −1,90 µs |

Medianas de seis blocos calculadas separadamente. As duas durações parciais podem não somar o total mediano. A recuperação vai da interrupção ao primeiro esvaziamento e inclui 250 ms programados. Todas as filas esvaziaram antes da última chegada agendada. A fila mediana passou de 26 itens no relançamento a 30 na prontidão.

¹ Por bloco, selecionamos as mesmas 1.000 consultas agendadas nas seis rodadas a partir da primeira prontidão observada entre as três falhas. A janela de um segundo inclui tempo após a fila esvaziar e pode incluir o fim da inicialização dos consumidores mais lentos. Δ p95 compara cada falha ao próprio controle sem falha. A mediana é calculada depois da subtração.

### Quanto se ganha por esperar?

Em cada bloco, subtraímos o Δ p95 livre do Δ p95 com teto. Sinal negativo favorece o teto. O contraste direto compara só os p95 das rodadas com falha, sem descontar o controle. A diferença entre as duas leituras ajuda a avaliar a sensibilidade à variação dos controles.

| Teto | Drenagem extra | Diferença ajustada de p95 | Blocos favoráveis | Diferença direta de p95 | Blocos favoráveis |
|---|---:|---:|---:|---:|---:|
| 150/s | +583,99 ms | −11,91 µs | 5/6 | −3,31 µs | 4/6 |
| 200/s | +290,78 ms | −1,47 µs | 3/6 | +1,24 µs | 2/6 |

A janela estrita de drenagem livre teve só 5 a 7 leituras por bloco e zero ou uma chegada nova. É curta demais para o p95 definido no protocolo, que exige pelo menos 100 leituras. Durante a drenagem estrita, o Δ p95 mediano foi +2,31 µs a 150/s e +14,12 µs a 200/s. Essas janelas têm tamanhos diferentes e não permitem uma comparação direta com o despacho livre. A unidade de comparação é o bloco. Seis blocos na mesma máquina virtual, sem margem de benefício mínimo ou prazo de drenagem pré-fixados, deixam o resultado exploratório.

### Custo local na nuvem

| Política | ACK/s na drenagem | CPU da rodada com falha | Δ CPU vs. controle | Pico RSS produtor | Pico RSS consumidor |
|---|---:|---:|---:|---:|---:|
| Livre | 4.681,64 | 405,47 ms | +43,49 ms | 18.862 KiB | 18.556 KiB |
| Até 200/s | 200,18 | 401,28 ms | +56,62 ms | 18.830 KiB | 18.576 KiB |
| Até 150/s | 149,86 | 401,46 ms | +14,92 ms | 18.846 KiB | 18.550 KiB |

A taxa de ACKs divide a contagem pela duração da drenagem. O primeiro envio pode ocorrer imediatamente, por isso a razão pode superar ligeiramente o teto nominal. A taxa livre reflete uma rajada de milissegundos e não estima capacidade sustentada. O tempo de CPU soma produtor e filhos, incluindo inicialização e fechamento do consumidor antes da auditoria dos efeitos. Os máximos de memória permanecem separados por papel. Nas falhas, a mediana do tamanho lógico do banco, WAL e SHM antes do fechamento foi 3.353.448 bytes. O banco final teve 20.480 bytes. Esses valores não representam bytes escritos fisicamente no disco.

## O que já sabemos sobre o N4020

Refizemos a auditoria do [EXP-001 e das duas réplicas](https://github.com/kingmaker-lab/Projeto-Limiar/tree/40845862ab6cb61cd96efb9c06465489dad47246/pesquisa/helios/exp-001/replica). As 48 rodadas tiveram 9.600 eventos, 96.000 consultas e zero perdas. As 12 falhas sem deduplicação duplicaram o evento 61. As 12 falhas protegidas não duplicaram nenhum efeito. Duas falhas, uma de cada grupo, ultrapassaram 1,99 s. Em 7 dos 11 pares protegidos com janela completa o p95 na drenagem aumentou. A mediana das diferenças foi +17,70 µs, com grande variação entre as campanhas.

**Achado da reanálise.** Nas 12 falhas protegidas, a fila mediana passou de 26 no relançamento para 40 na prontidão. O segundo número foi reconstruído contando chegadas registradas menos confirmações até aquele instante. No caso mais lento, a fila passou de 78 para 110 itens.

A análise em bounds.csv preserva os instantes históricos de prontidão, supõe ACK instantâneo e impõe o mesmo intervalo mínimo entre despachos do novo código. Calcula um limite inferior, sem simular o custo do sistema. Em 11 casos, a mediana do mínimo para drenar foi 766,67 ms a 150/s e 385,00 ms a 200/s. No outro caso, nem ACK instantâneo permitiria esvaziar a fila antes do fim da carga com um desses tetos. Os valores são condicionais aos instantes do EXP-001 e não são medições das políticas no N4020.

**Sem execução local do EXP-002.** O notebook estava ocupado. Nas quatro sondagens de três segundos em local/readiness.jsonl, a ociosidade ficou entre 16% e 60%. Duas verificações adicionais (check2.json e check3.json) deram 72,5% e 30,5%. Adotamos 80% de ociosidade mínima como critério operacional para esta bancada, além da supervisão e dos limites térmicos do projeto. Em uma leitura separada às 11h34 de Brasília, TCPU e x86_pkg_temp marcaram 94 °C. Nenhum teste de carga do EXP-002 foi iniciado no equipamento.

## Próximos experimentos propostos

1. **EXP-002 no N4020.** Repetir o piloto protegido com as três políticas e quatro segundos de carga em equipamento ocioso e supervisionado. Registrar quantas drenagens têm 100 consultas ou mais. Dimensionar a fase confirmatória após esse piloto e fixar antes dela o número de blocos, a margem material de p95 e o prazo máximo para a fila.
2. **EXP-003, controle adaptativo.** Ajustar a cadência pela fila observada e pelo p95 recente. Comparar com o despacho livre e o melhor teto fixo do ensaio local. Medir também o custo do controlador e o risco de a fila crescer sob carga contínua.
3. **EXP-004, falhas recorrentes.** Repetir interrupções antes do esvaziamento, manter chegadas e testar a persistência da fila em uma etapa isolada de queda do produtor. Registrar o maior atraso, requisições sem resposta, tempo com pendências e efeitos perdidos ou excedentes.

## Reprodução

[Desenho do EXP-002](https://github.com/kingmaker-lab/Projeto-Limiar/blob/c9a3117e486ba8dee7f41e289f642f5d3a6ed9aa/pesquisa/helios/exp-002/README.md). A coleta usou uma sessão temporária Vercel Sandbox em Linux x86-64, Xeon virtual, 1 vCPU, 2 GiB de memória, XFS, Python 3.9.25 e SQLite 3.40.0. O encerramento da sessão ocorreu após exportação das evidências. A primeira tentativa de importação, sem SQLite, está descrita em cloud/preflight.txt.

Para auditar os dados arquivados em Linux com Python 3.9 ou superior, sem iniciar a bancada, execute na pasta extraída.

```sh
sha256sum -c SHA256SUMS
python3 -B verify.py
python3 -B -m unittest -v
python3 -B contrast.py cloud/pilot/raw.jsonl | diff - contrasts.csv
python3 -B bound.py n4020-001.csv cloud/smoke/raw.jsonl cloud/pilot/raw.jsonl | diff - bounds.csv
```

A reanálise histórica pode ser refeita com `python3 -B baseline.py /caminho/exp-001 | diff - n4020-001.csv` usando o diretório do EXP-001 com as duas réplicas. Os dados históricos originais permanecem no Projeto Limiar.

Em uma máquina virtual Linux separada com SQLite disponível, estes comandos criam diretórios novos.

```sh
python3 -B run.py novo-smoke --mode cloud --blocks 1 --seconds 4 --seed 173
python3 -B analyze.py novo-smoke
python3 -B run.py novo-piloto --mode cloud --blocks 6 --seconds 4 --seed 20270101
python3 -B analyze.py novo-piloto
```

No N4020, use a opção `--mode n4020 --supervised-idle` apenas em sessão supervisionada com o computador ocioso. O executor checa os sensores antes de cada rodada, exige no máximo 79 °C para iniciar e interrompe o grupo de teste ao observar 85 °C ou mais. A amostragem de cerca de 80 ms pode perder picos. Não há repetição automática de falhas. O executor registra abortos e o analisador rejeita séries incompletas.

### Como ler os arquivos

- cloud/smoke e cloud/pilot mantêm as coletas separadas. Cada uma começa pelo controle positivo sem proteção, com bloco zero. A análise principal exclui esse controle e o teste funcional.
- meta.json guarda ambiente, ordem, duração, seed e hashes. Cada bloco contém as seis combinações em ordem sorteada. Nos seis blocos do piloto, cada combinação ocupou cada posição uma vez.
- raw.jsonl guarda uma linha por tentativa. A carga agenda 100 eventos e 1.000 leituras por segundo. FIFO em RAM, um item em voo, consumidor SQLite com WAL e synchronous FULL, unicidade por ID nos braços protegidos. A consulta independente acessa outro SQLite em memória. O relógio monotônico parte do início da carga. A latência inclui espera desde o horário agendado.
- sent registra instante em ns e ID. ack acrescenta quantas linhas a tentativa gravou. Um commit de 61 seguido de saída 71 deixa o item pendente. A nova tentativa gravou zero linhas sob proteção e uma sem proteção. O teto regula somente o intervalo entre despachos após prontidão e até a primeira fila vazia. Nos controles sem falha o teto permanece inativo.
- pairs.csv contém os pares por bloco. A janela de drenagem vai da prontidão inclusiva ao esvaziamento exclusivo. Se o primeiro esvaziamento ocorrer depois da última chegada agendada ou coincidir com ela, a duração sob carga é censurada. O instante final continua registrado. p95 usa posto arredondado para cima. summary.json agrega medianas. contrasts.csv recompõe os contrastes em microssegundos a partir dos registros.
- O escopo é uma queda do consumidor local. Ficam fora garantias de entrega distribuída, efeitos externos, perda de energia, rede e recuperação de um produtor com fila volátil.
