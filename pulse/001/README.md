# PULSE 001: atualidade observável

O [PULSE original](https://github.com/kingmaker-lab/The-Arsenal-/blob/0f6c8abd09867884b2ee26743eecc21ec014d517/apps/news-hub/worker.mjs) reúne notícias, clima e mercado. Este ensaio do Limiar responde a uma pergunta mais estreita: **o snapshot contém evidência de que a observação é recente?** O original permanece intacto e este projeto não consulta provedores, não publica serviço e não faz recomendações financeiras.

O `updatedAt` original identifica quando o coletor montou o pacote, não quando o dado foi observado. A análise usa:

- Clima: `current.observedAt`, somente se o exportador registrar a data com fuso de uma fonte conhecida. A resposta original consultada **não inclui** esse campo, logo uma temperatura disponível pode ter atualidade desconhecida.
- Mercado: `asOf` por item com preço numérico positivo. Uma cotação antiga pode ser normal fora do horário de negociação; não prova falha.
- Notícias: `published` por manchete, em ISO 8601 ou data RFC com fuso. Mede idade da publicação, não veracidade nem frequência de atualização.

`fresh` significa observado dentro do limite informado (inclusive); `stale`, fora dele; `unknown`, data ausente, inválida, sem fuso ou no futuro; `unavailable`, observação ausente. Esses estados são do snapshot e do limite escolhido, não um SLA do provedor. A saída não copia manchetes, preços, localizações ou URLs.

## Reproduzir offline

Requer Python 3.9+ e biblioteca padrão. A mesma entrada por arquivo ou stdin é adequada ao Termux; a validação abaixo foi em Linux com Python 3.12, **não foi executada em Android**.

```sh
cd pulse/001
python3 -B -m unittest discover -v
python3 -B audit.py fixtures/snapshot.json --now 2026-12-16T12:00:00Z --max-age-seconds 600
```

Use um envelope com as chaves `weather`, `markets` e/ou `news`, ou passe o corpo de um único endpoint com `--panel weather`, `--panel markets` ou `--panel news`. Use `-` no lugar do caminho para stdin. A entrada é JSON UTF-8 com até 1 MiB e 500 itens por painel. O horário de referência com fuso e o limite devem ser explícitos. Erros de entrada retornam código 1 sem imprimir os dados; uso inválido retorna 2.

### Cortes diferentes por painel

`--max-age-seconds` continua sendo o limite padrão para os painéis
presentes. Repita `--panel-max-age PAINEL=SEGUNDOS` para substituir esse
limite em painéis específicos. A saída também inclui os limites efetivos
em `panel_max_age_seconds` quando essa opção é usada. Sem substituições,
a saída original permanece idêntica. Os cortes são escolhas explícitas
da análise, não recomendações de SLA.

```sh
python3 -B audit.py fixtures/snapshot.json --now 2026-12-16T12:00:00Z \
  --max-age-seconds 600 --panel-max-age markets=57600 --panel-max-age news=599
```

Nesse controle sintético, a cotação com idade de 57.600 s passa a ficar
dentro do corte inclusivo e a notícia de 600 s sai do corte. A temperatura
sem horário de observação permanece com idade desconhecida.

### Usar a auditoria para decidir a próxima etapa de um script

Repita `--fail-on` com `stale`, `unknown` ou `unavailable`. O código de
saída é **3** quando o relatório contém pelo menos uma observação em
qualquer estado escolhido e **0** quando não contém. O JSON continua
idêntico, inclusive quando o código é 3. Sem essa opção, uma auditoria
válida sempre retorna 0. Erros de entrada ou de uso continuam retornando
1 e 2, respectivamente, sem relatório. O código 3 não indica falha do
provedor: apenas sinaliza que a condição local escolhida foi atendida.

```sh
python3 -B audit.py fixtures/snapshot.json --now 2026-12-16T12:00:00Z \
  --max-age-seconds 600 --fail-on stale --fail-on unavailable > resultado.json
```

Esse controle sintético retorna 3 e preserva as sete observações no JSON.

## Checagem curta no Termux (pendente em aparelho real)

Em um checkout local, com Python já disponível, rode só o teste do caminho
de entrada usado no aparelho. Ele não consulta a rede nem requer permissões:

```sh
cd pulse/001
python3 -B -m unittest test_audit.PulseTests.test_cli_transport_and_panel_parity -v
```

Registre a versão do Python, se era Termux real ou emulador e o resultado.
Não é necessário enviar snapshots pessoais. Uma execução Linux não substitui
essa verificação no Android.

## Evidência sintética

[A entrada](fixtures/snapshot.json) e [a saída exata](evidence/synthetic.json) registram sete observações: duas dentro do corte, uma fora, três de idade desconhecida e uma indisponível. O teste de CLI compara o resultado byte a byte, e os demais testes cobrem condições-limite, fonte temporal incorreta e falhas de entrada. A regressão de paridade usa arquivo e stdin, inclusive os três painéis em stdin, e compara a referência em UTC−03:00 com a evidência em UTC. São cinco invocações da CLI dentro desse teste. Não houve medição de disponibilidade nem de atualidade na rede.
