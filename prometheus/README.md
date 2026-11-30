# Protocolo Prometheus 🔥

*Da compreensão à criação.*

O Prometheus investiga quando um sistema consegue usar a experiência de execução para escolher como trabalhar. A unidade de investigação é uma decisão observável. Cada ensaio registra o que o controlador sabia ao decidir, quais alternativas estavam disponíveis e o que aconteceu depois.

## Três níveis de investigação do Limiar

| Nível | Pergunta | Evidência para registrar |
|---|---|---|
| I · Reprodução | Conseguimos reproduzir um resultado publicado nas condições descritas? | Referência, versão, procedimento, resultado esperado e divergências. |
| II · Extrapolação | O mecanismo continua funcionando quando alteramos uma condição? | Baseline, variável alterada, critério de avaliação e condição em que o efeito desaparece ou se inverte. |
| III · Descoberta | Que questão permanece aberta e qual observação derrubaria nossa explicação? | Revisão da literatura e dos precedentes mais próximos, hipótese e previsões registradas antes da coleta, controles, resultados completos e tentativa de replicação. |

O nível descreve a pergunta. Uma hipótese de nível III pode terminar refutada ou revelar que outro grupo já respondeu à questão. A contribuição inédita exige demonstrar o que os precedentes deixam em aberto.

## Arquitetura proposta e hipóteses

| Capacidade | Decisão ou teste experimental |
|---|---|
| Adaptar a execução | O controlador escolhe o tamanho do lote. Comparar trabalho concluído por janela sob o mesmo orçamento. |
| Reorganizar após falha | Interromper um executor entre processamento e confirmação. Medir tempo de recuperação, perdas e efeitos duplicados. |
| Preservar integridade | Retomar a partir de um checkpoint e confrontar o estado com uma referência independente. Usar as revisões do CERBERUS como precedente. |
| Aprender com o histórico | Comparar a última observação com uma política ajustada em execuções anteriores. Reservar sequências inéditas para avaliação. |
| Avaliar estratégias | Reaplicar a mesma carga e sequência de eventos a cada política. Registrar custo de decisão e de troca. |
| Distribuir trabalho | Comparar execução local e delegada entre Debian x86 e um dispositivo ARM, incluindo transferência e confirmação no tempo total. |
| Identificar limites | Variar persistência da carga e atraso de observação. Registrar também os regimes em que uma política fixa vence. |

O núcleo proposto recebe uma tarefa, o controlador escolhe onde e como executá-la e o executor devolve resultado e custo ao histórico. No primeiro ensaio, orçamento e conclusão são simulados. Recuperação, distribuição e aprendizado entre execuções são hipóteses futuras.

| Linguagem | Papel quando a pergunta exigir |
|---|---|
| C | Núcleo e replay de decisões do PRM-001. |
| Rust | Propriedade dos buffers, limites de recursos e validação de checkpoints. |
| Zig | Comparação de alocadores sob o mesmo traço de alocações. |
| Julia | Modelo do custo esperado e análise de sensibilidade. |
| Elixir | Supervisão de executores e medição da recuperação. |
| Haskell | Modelo de transições para verificar invariantes da confirmação. |
| Verilog | Simulação ciclo a ciclo de uma fila de tarefas com capacidade limitada. |
| Assembly | Medição de rotinas críticas em uma microarquitetura identificada. |

## PRM-001 · Quanto vale a última observação?

Ensaio exploratório de nível II. A hipótese é que dimensionar o próximo lote pelo último orçamento observado pode superar as duas políticas fixas quando os regimes persistem. O critério é concluir mais unidades nas mesmas 32 janelas. Recusas e trocas são registradas separadamente.

Cada janela comporta 2 ou 8 unidades. Há trabalho disponível o tempo todo. Um lote acima do orçamento é recusado por inteiro. Após cada tentativa, inclusive uma recusa, o controlador recebe o orçamento exato daquela janela. A política adaptativa começa com 2. A troca de lote tem custo zero no modelo.

Da raiz do projeto, execute:

```sh
cc -std=c11 -Wall -Wextra -Werror -pedantic prometheus/prm001.c -o /tmp/limiar-prm001
/tmp/limiar-prm001
```

| Orçamento em 32 janelas | Fixa 2 | Fixa 8 | Última observação |
|---|---:|---:|---:|
| Sempre 2 | 64 | 0 | 64 |
| Sempre 8 | 64 | 256 | 250 |
| Blocos alternados de 8 janelas, começando em 2 | 64 | 128 | 146 |
| Alternância a cada janela, começando em 2 | 64 | 128 | 34 |

Os dois últimos cenários têm o mesmo orçamento total. Nos blocos, o controlador aproveita várias janelas após observar a mudança. Na alternância rápida, cresce justamente quando a capacidade volta a cair. Os números são contagens determinísticas de trabalho simulado. A próxima pergunta é em que duração de regime o ganho desaparece conforme aumentam o atraso da observação e o custo de trocar de lote. O teste em hardware precisará medir ambos.

## Ensaios em hardware

[Execução local e recuperação de blocos](real/README.md) reúne o núcleo C, o controlador reproduzível e as medições por tentativa e por interrupção no Celeron N4020.
