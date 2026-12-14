# Horizon 001 — plano do ensaio pareado

**Estado:** plano prospectivo; nenhum ensaio sob carga foi realizado. O [piloto no N4020](evidence/n4020-2026-12-14.json) verificou o caminho de pipe anônimo sem carga induzida. A próxima rodada mede o efeito de **uma única carga controlada de CPU** no mesmo caminho, não a eficácia de um coletor de segurança. Não inclui pressão de disco, memória ou rede.

## Antes da execução

- Manter a versão do Python, formato, relógio e parâmetros do piloto: 24 marcadores por janela, intervalo de 12 ms, fechamento 12 ms após a última emissão agendada e corte 45 ms após o fechamento agendado. Registrar o hash do executor e congelar o protocolo antes de observar os resultados.
- Definir dois blocos por par: **A**, sem carga induzida, e **B**, uma única tarefa benigna, independente do emissor e observador, com consumo-alvo de meia CPU lógica. Medir a CPU da tarefa contra tempo monotônico; a carga B só será considerada comprovada se consumir 0,35 a 0,65 CPU lógica na janela de verificação do bloco (ao menos 2 s). Contabilizar também CPU total da máquina por bloco para documentar carga de fundo. Não chamar A de repouso absoluto.
- Especificar o sensor de temperatura confiável do pacote antes de autorizar a carga e ensaiar a regra de parada sem aquecer a máquina. Pré-condição proposta: até 75 °C no início; parada a 80 °C, sensor ausente ou inválido, ou perda de controle do processo; qualquer limite inferior já estabelecido prevalece. Após parada térmica, não reiniciar automaticamente. Registrar interrupções e não tratar o bloco como medição concluída.
- Validar em ambiente isolado o executor de carga, o encerramento em falha e o contador de CPU. Não instalar, manter processo de fundo ou usar toda a CPU do N4020. Sem sensores, guardas e verificação de carga validados, não iniciar B.

## Ordem e análise

- Planejar 30 pares, com 15 ordens AB e 15 BA embaralhadas antes de rodar. Usar a mesma sequência de marcadores nas duas condições. Fazer pausa após cada bloco B e só iniciar o seguinte quando temperatura e carga de fundo atenderem ao preflight. Guardar IDs de par e condição, não logs do host.
- **Desfecho primário:** diferença pareada B−A na quantidade de marcadores que não chegaram até o corte; separar atraso, ausência observada e emissão tardia. **Secundários:** mediana de latência entre os marcadores recebidos, máximo observado, CPU do emissor/observador e contagem por estado de cobertura. Comparar latência somente acompanhada da taxa de entrega; perda seletiva pode esconder a cauda. Resumir por par, sem tratar 720 marcadores de uma condição como 720 ensaios independentes.
- Repetir controles de fechamento zero e sem fechamento em ambas as condições, fora do denominador primário. O classificador deve chamar o primeiro de completo e o segundo de indeterminado. O executor atual aplica o corte retrospectivamente; tempo de sinalização da lacuna exigirá um temporizador de observação em tempo real e fica fora desta rodada.
- Registrar todos os blocos iniciados, inclusive falhas de guarda e carga não comprovada. Reportar pares completos, interrupções e motivos separadamente; não substituir silenciosamente pares, alterar corte nem prolongar a amostra em resposta a resultados. Se não houver diferença, reportar o limite da amostra, sem alegar equivalência ou perda impossível.
