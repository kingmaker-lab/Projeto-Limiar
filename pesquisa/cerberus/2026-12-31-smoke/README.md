# CERBERUS EXP-CER-II-002 · verificação de encerramento

31/12/2026 · revisão `38020965ca016388c5fb0dbb7d0b78f40510b679` · Linux isolado, AMD EPYC · Python 3.12.16, SQLite 3.55.0.

**Smoke sintético, não coleta no N4020.** 47 testes Python de integração, snapshot, runner e análise aprovados. O perfil de 1 MiB/8 revisões/1 repetição executou as sete políticas. As seis com snapshots recuperaram e cumpriram ambos os limites de RPO; o controle sem snapshot não recuperou, corretamente representado sem RPO/RTO. Não houve erros de sondagem. Nenhum percentil p95/p99 de sondagem atingiu o tamanho mínimo de amostra; não há intervalos de confiança para uma repetição. Os minutos de RPO são virtuais. Não inferir vantagem, custo físico no N4020, perda de energia ou adequação a produção.

## Evidência e reprodução

- [Registros brutos](results.json), [análise](analysis.json), [resumo](summary.csv), [contrastes](contrasts.csv), [hashes](SHA256SUMS).
- Os três arquivos de análise foram regenerados byte a byte em um segundo diretório.
- Na pasta deste relatório: `sha256sum -c SHA256SUMS`.
- Na pasta `cerberus/phase-ii` da revisão de origem:

```sh
python3 -B -m unittest discover -s tests -v
python3 -B -m cerberus.exp002 --profile smoke --steps 8 --output-dir /tmp/cer-smoke-novo
python3 -B -m cerberus.exp002_analysis /tmp/cer-smoke-novo/results.json --output-dir /tmp/cer-analysis-nova
```

Para regenerar exclusivamente a análise, apontar o último comando para o `results.json` arquivado e uma pasta nova. A nova coleta pode produzir tempos diferentes. [Protocolo completo](../../../cerberus/phase-ii/docs/experiment-002-recovery-cost.md).
