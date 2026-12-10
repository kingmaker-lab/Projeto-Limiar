# Mercurius · C03 decimal

**PASS** · 2.014 casos, zero divergências entre ABAP transpilado e Go.
A segunda execução gerou um relatório idêntico byte a byte.
As duas rodadas usaram Linux x64, Node 24.24.0 e Go 1.24.4.

| Bruto | Desconto | Líquido em ABAP e Go | Caso |
| ---: | ---: | ---: | --- |
| 1,0049 | 0 | 1,00 | Imediatamente abaixo da meia unidade de centavo |
| 1,0050 | 0 | 1,01 | Empate positivo |
| −1,0050 | 0 | −1,01 | Empate negativo |
| 1,0149 | 0,0050 | 1,01 | Subtração antes do arredondamento |
| 0 | 0,0049 | 0,00 | Zero após arredondar um líquido negativo |
| 9,9950 | 0 | 10,00 | Transporte para a unidade seguinte |
| 100.000,0000 | −100.000,0000 | 200.000,00 | Limite superior do líquido |
| −100.000,0000 | 100.000,0000 | −200.000,00 | Limite inferior do líquido |

A grade exercitou 2.001 líquidos consecutivos de −0,1000 a +0,1000
em passos de 0,0001. Os 13 casos de referência também têm resultados
esperados explícitos, conferidos junto com a paridade.

SHA-256 dos 2.014 resultados: `ef4e64adf0f6bbe2061c370e69524c29d0672146c110ffb7661228a201216854`.

O teste cobre a regra aritmética no runtime local do transpiler.
O journal do piloto continua recebendo documentos em centavos inteiros.
A execução ABAP nativa em SAP permanece pendente.

[Evidência JSON](c03-decimal.json) · [Reprodução e contrato](../README.md#c03--conciliação-com-arredondamento-decimal)
