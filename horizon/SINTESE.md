# Síntese da pesquisa existente · versão inicial

## Onde as evidências convergem

As experiências de eficiência e recuperação do Limiar mostram que um efeito observado num recorte não se torna um limite geral. Em Prometheus, um cruzamento estimado numa campanha não reapareceu no fatorial. Isso é informação sobre o limite da previsão, não razão para apagar a campanha anterior. Em ARES, medir o custo composto da decisão junto com o restante do trabalho impediu confundir adaptação com ganho demonstrado. O ponto comum é metodológico: declarar condições, definir a referência e preservar o que contrariou a hipótese.

O Cerberus original acrescenta as fronteiras de responsabilidade: a interface que entrega evidência precisa ser separável da regra que a interpreta. O Ícarus reforça que observar também usa recursos. NEXUS e Mercurius oferecem precedentes diferentes: reservar dados para verificar uma hipótese sem recalibração e deixar o conteúdo da evidência rastreável, respectivamente. As fontes completas e suas limitações estão no [inventário](EVIDENCIAS.md).

## O que isso significa para os limites estocásticos

A questão que emerge dessas evidências é quanto da conclusão de um detector é sustentado pelos dados que ele realmente recebeu. Uma mudança no comportamento sob coleta íntegra e uma coleta que omite parte dos eventos podem reduzir a qualidade do resultado por motivos distintos. Um alerta pode falhar porque o evento não chegou a tempo ou porque a regra, mesmo recebendo o que precisava, não o reconheceu. A primeira pergunta é de cobertura e a segunda é de decisão; nenhuma deve ser inferida apenas do total de alertas.

Isso é uma síntese e uma direção de pesquisa, não uma lei demonstrada pelos estudos anteriores. Não há ainda uma função validada que estime a degradação do detector, uma faixa de falsos alertas confirmada nem uma medição física própria do Horizon. Também não há evidência, neste recorte, para concluir que SIEMs ou EDRs como classe falham sob as mesmas condições.

## Critério para ampliar o inventário

Cada entrada nova precisa trazer revisão, fonte, ambiente, unidade de comparação, resultado observado e suas limitações. Marcar de forma explícita se a conclusão é demonstrada no recorte, não reproduzida, inconclusiva ou apenas uma hipótese. Até esse inventário ganhar cobertura suficiente, o trabalho aqui continua documental: não há aplicação HADES, agentes nem novos experimentos neste branch.
