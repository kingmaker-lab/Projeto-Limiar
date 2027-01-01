# Hélios EXP-002 — auditoria complementar da instrumentação de leituras

01/01/2027 · Banco sintético · **Smoke funcional, não campanha confirmatória.**

## Auditoria do piloto existente

O pacote Helios-EXP-002-piloto.zip (SHA-256 `07db37d4372e83f04207552647c51a9a3ee68ab3b8bf01b3a7bc4f09f6092b63`) foi auditado offline, sem modificar seus arquivos. 24 entradas do manifesto conferidas; 12 testes aprovados; as análises arquivadas foram reconstruídas byte a byte. Nos seis blocos principais em Xeon virtual, 36 rodadas protegidas, 14.400 eventos, 18 reentregas, zero efeitos faltantes, inesperados ou excedentes, e 144.000/144.000 leituras agendadas concluídas. O p95 da janela fixa original é agenda→conclusão, não despacho→conclusão: a versão original registrava somente a duração da agenda a conclusão, deixando o instante de despacho da leitura indisponível. As janelas estritas do braço livre não tinham 100 amostras.

## Complemento isolado

Sem substituir o trabalho acima, copiamos a bancada original e adicionamos somente o registro explícito do ID, agenda, despacho, conclusão e estado de cada leitura bem-sucedida. O código de análise distingue os dois p95, enumera os estados terminais possíveis e recusa cobertura incompleta. A fixture negativa 100 agendadas/60 concluídas em 10 ms/40 timeouts retorna p95 de 10 ms entre sucessos, mas reprova o gate de cobertura. O gate avalia completude e tamanho mínimo; não decide superioridade de uma política.

Original: trial.py SHA-256 080ebe620556f8bc3762af134d54907c207dc433b7e264a82c0f8b002303b7c1; run.py e analyze.py mantidos idênticos. Os hashes da versão medida estão em measurement/meta.json. Referência do desenho: [PR #51](https://github.com/kingmaker-lab/Projeto-Limiar/pull/51).

## Resultado do smoke complementar

- Cloud EPYC virtual, Python 3.12.16, SQLite 3.55.0, 1 bloco x 6 braços protegidos, 3 s por rodada; 1 controle positivo separado.
- 18.000/18.000 leituras protegidas com agenda, despacho, conclusão e estado registrado; 21.000/21.000 incluindo controle. Zero timeout, falha, pendente ou sem envio nas rodadas concluídas.
- 1.800 eventos protegidos, 3 reentregas, zero efeito faltante, inesperado ou excedente. Controle positivo sem proteção duplicou exclusivamente o evento 61.
- Em uma única rodada de cada política com falha: livre 28,27 ms de drenagem / 1131,94 ACK/s; 150 tentativas/s 620,47 ms / 149,89 ACK/s; 200 tentativas/s 289,69 ms / 200,21 ACK/s. Drenagem e ACK/s são medidas distintas do teto de tentativas; o denominador curto influencia a razão. CPU e picos RSS por papel em pairs.csv.
- Os p95 durante a rodada completa, em µs, agenda→conclusão e despacho→conclusão respectivamente: livre 87,077 e 5,709; 150 79,972 e 4,998; 200 80,479 e 3,956. São métricas descritivas, de janelas inteiras, e NÃO evidência de vitória do teto. O p95 estrito do despacho livre permanece nulo (29 amostras), abaixo do mínimo.
- Nenhum ensaio foi realizado no notebook N4020. Os relógios e a instrumentação adicionais mudam o custo; não se combina este bloco com o piloto Xeon.

Limitação: o executor atual retorna a trilha de leituras ao final de uma rodada bem-sucedida; se a rodada for abortada antes da serialização, não comprova estados individuais. O verificador rejeita rodadas incompletas, sem atribuir falsamente os agendamentos a sucessos ou timeouts. Antes de uma campanha confirmatória, persistir os estados parciais de abortos e congelar margens e réplicas. Uma fixture de timeout testa a análise, não uma medição de timeouts reais.

## Reprodução offline

```sh
sha256sum -c SHA256SUMS
python3 -B -m unittest -v test_read_coverage
python3 -B verify_archived.py
```

Cada gzip contém exatamente uma linha JSONL original. A verificação reconstrói o arquivo integral e os três relatórios sem iniciar carga. Para uma nova execução exclusiva em VM de descarte: `python3 -B run.py novo-smoke --mode cloud --blocks 1 --seconds 3 --seed 20270101`. Não rodar no equipamento físico.
