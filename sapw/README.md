# SAPW · Emulação e inspeção de interfaces

Primeiro protótipo independente do Projeto Limiar. Um conector envia pedidos sintéticos ao serviço HTTP local. O domínio verifica quantidade e transição de estado, grava pedido e evento no mesmo snapshot e devolve uma versão por ETag. O operador controla a sessão por CLI. O experimento anterior de custo de checkpoint permanece independente.

## Executar

Requer Go 1.23+ e a biblioteca padrão. A partir de `sapw/`:

```sh
go test -v ./...
go build -o /tmp/sapw .
/tmp/sapw serve -port 8080 -dir session -profile transient.json
```

Em outro terminal:

```sh
/tmp/sapw proxy -port 8081 -upstream-port 8080 -dir session
```

Enviar o POST três vezes em uma sessão nova produz 201, 503 e 201. A terceira chamada representa o retry da segunda. O perfil injeta a falha antes da mutação. Uma repetição após sucesso cria outro pedido.

```sh
curl -i -H 'Content-Type: application/json' -d '{"Quantity":2}' http://127.0.0.1:8081/odata/Orders
curl -i -X PATCH -H 'If-Match: "1"' -H 'Content-Type: application/json' -d '{"Status":"Confirmed"}' 'http://127.0.0.1:8081/odata/Orders(1)'
curl -G --data-urlencode "\$filter=Status eq 'Confirmed'" --data-urlencode '$top=5' http://127.0.0.1:8081/odata/Orders
/tmp/sapw inspect -dir session -errors
/tmp/sapw replay -dir session
```

## Contrato e módulos

| Arquivo | Comportamento |
|---|---|
| contracts.json e emulator.go | Coleção configurável, estados ordenados e quantidade máxima. GET, POST, PATCH e DELETE. Quantidade é um inteiro positivo. A transição avança um estado por vez. Alteração e exclusão exigem If-Match. GET da coleção aceita $top de 0 a 100, $skip, $orderby por ID e $filter por igualdade de Status. |
| transport.go e transient.json | O perfil seleciona método e rota exatos. Every aplica a regra a cada enésima chamada, contado desde a partida do processo. Status aceita 0, 429 ou 503. DelayMS adiciona até 3 s. |
| proxy.go | Reverse proxy HTTP com destino fixo em loopback. proxy.jsonl registra horário, status e tempo. A inspeção de domínio e o identificador de correlação são produzidos no emulador. |
| main.go | Comandos de controle, restauração a partir de state.json, consulta de traces e replay em estado temporário. seed-count gera N pedidos iniciais em sequência determinística. |
| delivery.go | GET /events expõe os eventos de domínio. O comando deliver envia eventos pendentes por POST ao receptor local e guarda cursor por porta após confirmação. |

Para exercitar o webhook, inicie um receptor em 127.0.0.1:9010 que aceite POST /events e execute `/tmp/sapw deliver -dir session -upstream-port 9010 -duplicate`. A entrega é pelo menos uma vez. X-Event-ID é estável por sessão para deduplicação pelo receptor. O entregador tenta até três vezes em erro de transporte, 429 ou 503 com esperas de 50 e 100 ms. Execute um entregador por destino e um servidor por pasta.

## Diagnóstico e limites do piloto

trace.jsonl registra horário, correlação gerada, status, veredito, bytes do corpo recebido e microssegundos de processamento até a construção da resposta. A captura usa lista permitida de campos sintéticos. Credenciais e headers livres ficam fora. Uma requisição com dados fora da lista mantém o diagnóstico e impede o replay integral daquela sessão. O replay exige a mesma configuração de contrato, a mesma população inicial e o trace desde o início da sessão. Ele reaplica a decisão de falha gravada e compara status e digest da resposta lógica, incluindo corpo e ETag. Temporização e efeitos externos de webhooks ficam fora dessa comparação.

Os testes cobrem persistência, concorrência otimista, filtro e paginação, redação, proxy, erro transitório e retry, webhook duplicado, cursor e replay. A integração usa o parser e o transporte HTTP de Go sobre net.Pipe. O dial TCP em porta real requer uma execução no host. A inspeção serializa as requisições no piloto para preservar a ordem de replay.

O contrato usa um subconjunto de convenções de consulta do [tutorial oficial OData](https://www.odata.org/getting-started/basic-tutorial/). Metadados EDM, interoperabilidade com um cliente SAP, TLS e resposta truncada ficam para validação futura. A persistência por snapshot cobre reinício de processo. A resistência a perda de energia exige ensaio separado.

POST, PATCH e DELETE aceitam um cabeçalho opcional `Idempotency-Key` por operação lógica. O snapshot confirma pedido, evento e recibo na mesma substituição de arquivo. Repetir a requisição com a mesma chave recupera a resposta original, inclusive após reinício. Reutilizar a chave com outro conteúdo retorna 409. O histórico conserva os recibos durante toda a sessão. O webhook continua com entrega pelo menos uma vez e requer deduplicação por X-Event-ID no receptor.
