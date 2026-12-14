# Horizon 001 — verificação térmica de uma amostra

O utilitário lê apenas `type` nas zonas térmicas do Linux e `temp` no único sensor que se identifica como `x86_pkg_temp`. Não fixa o número da zona, não usa rede, não inicia processos de carga e não altera a máquina. Um sensor ausente, ambíguo ou ilegível, uma descoberta incompleta, ou uma leitura inválida bloqueiam a decisão. A decisão é descartável: nunca reutilize uma amostra anterior para iniciar ou continuar um bloco.

```sh
# Testes inteiramente simulados. Não leem o sensor.
python3 -B horizon/001/thermal_preflight.py --self-test

# Verifica se a temperatura da amostra permite iniciar, sem iniciar nada.
python3 -B horizon/001/thermal_preflight.py preflight

# Lê uma amostra de monitoramento, sem iniciar ou parar nada.
python3 -B horizon/001/thermal_preflight.py monitor
```

Por padrão, o pré-voo só permite até 75 °C (inclusive), e o monitoramento manda interromper a partir de 80 °C (inclusive). Havendo política local mais conservadora, use `--start-limit-mc` e `--stop-limit-mc` para reduzir os limites; os argumentos são em milésimos de grau Celsius. O programa aceita leituras inteiras de 1 a 120 °C como faixa plausível do sensor e bloqueia valores fora dela.

A saída JSON tem a fase, `allowed`, o motivo e, se válida, a temperatura da amostra. Código de saída 0 significa apenas que **esta** amostra está dentro do limite para **esta** fase. Código 3, ausência de saída ou falha de execução não autorizam prosseguir. `monitor` não autoriza início. Não publique leituras atuais do equipamento ou diagnósticos do host junto com evidências do ensaio.

Este é um componente de decisão, não um controlador. Antes de rodar o [ensaio pareado](PAIRED-PILOT.md), ainda é necessário validar em ambiente isolado o executor, a interrupção comprovada do processo, a cadência de amostragem, a supervisão em caso de falha e a medição independente da carga. Não foi executada carga para validar este utilitário.
