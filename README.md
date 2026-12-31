# Projeto Limiar

**Beyond Limits · Laboratório de pesquisa experimental da The Workshop**

O Limiar investiga o que arquiteturas compactas conseguem fazer sob restrições reais de computação. Cada frente parte de uma pergunta verificável, registra seus critérios de avaliação e publica evidências para que outras pessoas possam reproduzir os testes e examinar os limites dos resultados.

[Portal do Projeto Limiar](https://workshop-limiar.wolfpackworkshop.workers.dev/) · [Publicações versionadas](pesquisa/README.md) · [Mapa histórico da The Workshop](https://github.com/kingmaker-lab/The-Workshop./blob/main/docs/MAPA-DO-REPOSITORIO.md)

## Frentes de pesquisa

| Frente | Pergunta de pesquisa | Onde começar |
| --- | --- | --- |
| **ICARUS** · Eficiência computacional | Quanto trabalho pode ser evitado com computação seletiva dentro de um limite de perda de qualidade? | [Seis experimentos do Ciclo I e publicações de ATHENA, GAUSS, ATLAS e OMEGA](pesquisa/README.md) |
| **CERBERUS Fase II** · Resiliência de software | Como validar, ativar, auditar e recuperar configurações e o próprio banco após falhas, sem perder consistência? | [AEGIS/ATLAS/PHOENIX e EXP-CER-II-001/002 de snapshot e custo](cerberus/phase-ii/README.md) |
| **OUROBOROS Fase II** · O Limiar da Serpente | Que propriedades uma rede de Feistel de 16 bits apresenta em condições experimentais controladas? | [Laboratório offline, dados sintéticos e roteiro de reprodução](ouroboros/phase2/README.md) |
| **JANUS** · Beyond Language | Uma arquitetura compacta consegue representar significado, interpretar contexto e produzir inferências verificáveis sem depender de um LLM em execução? | [Protocolo, hipóteses e roadmap](janus/README.md) |
| **HÉLIOS** · Engenharia resiliente | Como preservar efeitos corretos e recuperar a carga após falhas sob limites computacionais? | [EXP-001: piloto e duas réplicas](pesquisa/helios/exp-001/replica/README.md) · [Critérios de evidência](pesquisa/helios/exp-001/replica/modelos.md) |
| **HERMES** · Mercurius | Como preservar idempotência, auditoria e recuperação na conciliação fiscal sintética? | [CLI e metodologia](hermes/mercurius/README.md) · [Resultados do lote](hermes/mercurius/results/batch-2301.md) |
| **HORIZON** · Cobertura de observação | Como distinguir uma janela silenciosa de uma janela sem dados suficientes? | [Piloto no N4020](horizon/001/README.md) · [Plano do ensaio pareado](horizon/001/PAIRED-PILOT.md) |
| **PROMETHEUS** · Checkpoints e recuperação | Quando o custo de gravar o estado compensa o trabalho preservado após uma interrupção? | [Campanhas pareada e fatorial](experiments/checkpoint/README.md) |

## Evidências e limites

- **Hélios EXP-001:** em 48 rodadas no N4020, 9.600 eventos e 96.000 leituras, houve 12 efeitos duplicados sem proteção e nenhum com proteção, sem perdas. Duas falhas excederam a janela de 1,99 s; o efeito na latência é inconclusivo. [Dados e limites](pesquisa/helios/exp-001/replica/README.md).
- **Horizon 001:** 72 de 72 marcadores locais chegaram antes do corte no N4020, sem carga induzida. O classificador distinguiu janelas vazias com confirmação de janelas sem confirmação. A próxima etapa sob carga está planejada e ainda não foi executada. O ensaio não mediu a cobertura de um coletor de segurança.
- **Prometheus:** o cruzamento exploratório perto de 157 KiB não se reproduziu na campanha fatorial. As duas evidências e os comandos de reprodução continuam disponíveis lado a lado.
- **Hermes:** o [acervo Mercurius pode ser verificado offline](hermes/mercurius/README.md#conferir-os-relatórios-arquivados-sem-o-render). Essa conferência não consulta o banco hospedado nem verifica se o Render responde agora.

## CERBERUS × LIMIAR · Trilha de recuperação

A linha de arquitetura original permanece em The Workshop. No Limiar, a Fase II usa AEGIS/ATLAS/PHOENIX para políticas transacionais autenticadas e investiga continuidade, backup e recuperação. O **EXP-CER-II-001** adiciona snapshots SQLite com manifesto autenticado e verificação contra rollback, sob um modelo de confiança explícito.

- [Código e procedimentos de recuperação](cerberus/phase-ii/README.md)
- [Protocolo EXP-CER-II-001](cerberus/phase-ii/docs/experiment-001-snapshot.md)
- [ADR 003 e limites da âncora](cerberus/phase-ii/docs/adr/003-snapshot-ancora.md)

O **EXP-CER-II-002 | O Custo da Sobrevivência** compara cadências de snapshot fixas, por revisões e adaptativas, com carga SQLite sintética, sondagem TCP local e relatórios reproduzíveis.

- [Metodologia e execução do EXP-CER-II-002](cerberus/phase-ii/docs/experiment-002-recovery-cost.md)
- [ADR 004: custo e cadência](cerberus/phase-ii/docs/adr/004-cadencias-e-custo-de-recuperacao.md)

A instrumentação opera localmente, sem novos serviços externos. Medições no N4020 continuam pendentes; os minutos de RPO do runner são virtuais, não tempo real.

## Ouroboros Fase II · Resultados

Nos ensaios diferenciais com entradas de um e dois bits alterados, **o excesso observado em oito rodadas ficou abaixo dos limiares ajustados em nove e doze** nas oito chaves sintéticas avaliadas. Os ensaios lineares com máscaras de até dois bits ficaram abaixo dos limiares em todas as configurações, sem vantagem consistente de doze sobre nove no recorte medido.

Nove rodadas são a menor configuração avaliada que ficou abaixo de ambos os limiares diferenciais em todas as chaves. O modelo segue restrito à pesquisa experimental com blocos de 16 bits e chaves de 32 bits. A reprodução independente está pendente. [Resultados, critérios e dados](ouroboros/phase2/README.md#resultados-e-conclusões)

## JANUS · Beyond Language

Derivado do **Argus Project v0.4**, JANUS começa pela auditoria do tokenizador e dos mecanismos de análise. O relatório da auditoria orientará o reaproveitamento do Argus e a definição de uma linha de base reproduzível.

| Etapa | O que investiga | Estado |
| --- | --- | --- |
| **JAN-001 · LOGOS** | Tokenização e representação semântica | Aberta · auditoria inicial pendente |
| **JAN-002 · MNEMOSYNE** | Memória semântica persistente | Programada |
| **JAN-003 · HERMENEUS** | Interpretação contextual | Programada |
| **JAN-004 · SOPHIA** | Inferência lógica e relacional verificável | Programada |

O roteiro segue com **NOESIS** para avaliar generalização, **GNOSIS** para integrar os mecanismos e **JAN-OMEGA** para validar a arquitetura completa.

[Entregáveis, critérios de aceite e metodologia](janus/README.md) · [JANUS no portal](https://workshop-limiar.wolfpackworkshop.workers.dev/#janus)

## Como consultar e reproduzir

- **Consultar resultados.** O [índice de publicações](pesquisa/README.md) aponta para os commits da The Workshop que registram os experimentos e artigos.
- **Executar os laboratórios.** Os guias de [CERBERUS](cerberus/phase-ii/README.md) e [OUROBOROS](ouroboros/phase2/README.md) registram requisitos, comandos e procedimentos de teste. O laboratório de OUROBOROS usa dados sintéticos e tem finalidade de pesquisa.
- **Acompanhar hipóteses abertas.** A [metodologia do JANUS](janus/README.md#metodologia-experimental) descreve como comparar qualidade, generalização, latência e consumo de recursos. O protocolo prevê a publicação de resultados negativos e inconclusivos.
