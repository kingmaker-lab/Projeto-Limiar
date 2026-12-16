# PULSE Genesis · núcleo computacional

Núcleo experimental C17 para cargas sintéticas locais de CPU e memória, com threads POSIX e telemetria JSONL. Não recebe endereços, executáveis ou dados externos e não requer rede ou privilégios de administrador. É distinto do PULSE 001 em `pulse/001`, que audita instantâneos do News Hub.

## Compilar e testar em Linux

Requer CMake 3.16 ou posterior, um compilador C17, threads POSIX e Make ou Ninja. A partir da raiz do repositório:

```sh
cmake -S mobile/genesis-compute -B mobile/genesis-compute/build -DCMAKE_BUILD_TYPE=Release
cmake --build mobile/genesis-compute/build --parallel 2
(cd mobile/genesis-compute/build && ctest --output-on-failure)
```

## Comparação pequena e reproduzível

```sh
mobile/genesis-compute/build/pulse run --tasks 11 --words 32 --seed 42 --budget-bytes 767 --workers 1
mobile/genesis-compute/build/pulse run --tasks 11 --words 32 --seed 42 --budget-bytes 767 --workers 4
mobile/genesis-compute/build/pulse bench --repeat 3 --tasks 11 --words 32 --seed 42 --budget-bytes 767 --workers 4 --target-ms 1
```

As cinco amostras devem trazer o checksum `c524fe3aabba2d06`. A referência com um executor reserva 256 bytes da área de trabalho; os modos com quatro executores solicitados são limitados a dois pelo orçamento e reservam 512 bytes. Essa comparação verifica o resultado e o limite da área de trabalho, não vantagem de tempo. Pilhas de threads, metadados, biblioteca e memória residente total ficam fora do orçamento.

`run` emite uma amostra; `bench` repete a configuração (`--repeat`, padrão 5). Os códigos de saída são 0 em sucesso, 1 em falha de execução e 2 para argumentos inválidos. O ajuste opcional via `--target-ms` muda a largura do lote seguinte: reduz acima do alvo, aumenta abaixo da metade do alvo, respeitando o orçamento. Não é um prazo rígido. Em uma carga tão curta, não se espera necessariamente ajuste.

## Escopo da evidência

O CI valida Linux em Release com avisos tratados como erros e em Debug com UBSan. Termux/Android, ARM, temperatura e desempenho sustentado permanecem não verificados; não se extrapolam os testes Linux para essas plataformas. O recorte preserva apenas o runner local C17, a CLI e os testes do protótipo Genesis (commit de origem `aab6d21a132eec1e7c2791461a6e0051e812111a`).
