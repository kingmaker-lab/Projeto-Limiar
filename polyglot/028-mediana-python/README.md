# 028 · Mediana (Python)

Valida evidências sintéticas AB/BA em JSON Lines, sem executar os programas sob teste. Python 3.9+ (biblioteca padrão). O Genesis mede seu próprio runner; Mediana recebe tempos produzidos por qualquer linguagem e confere o pareamento antes de agregá-los.

`python3 mediana.py < samples.jsonl` lê UTF-8, até 10.000 registros, 4.096 bytes por linha. Cada linha contém `pair`, `position` (1 ou 2), `arm` (A ou B), `workload`, `checksum` (SHA-256 hexadecimal minúsculo da saída) e `elapsed_ns` (inteiro positivo). Cada par precisa de dois braços e digest idêntico. Use um workload por arquivo, mesmo protocolo de medição e igual número de ordens AB e BA. O digest pode variar entre pares se a entrada sintética variar; o identificador de workload descreve o desenho comum.

A saída resume cobertura recebida, mediana de cada braço e mediana das diferenças **pareadas** B−A. Campos `twice_ns` divididos por dois dão nanossegundos; essa representação mantém exatas as medianas fracionárias. Diferença negativa favorece B. Entrada inválida retorna 2 sem emitir resultado parcial. Ausências de pares completos, aleatorização, equivalência semântica, sinais térmicos e significância estatística exigem controles adicionais; o programa não os certifica.

Teste: `python3 -B -m unittest -v`.
