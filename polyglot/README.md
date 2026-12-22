# Operação Polyglot

Aplicações independentes do Projeto Limiar, cada uma implementada e testada na sua linguagem. Os guias por projeto indicam os requisitos, o comando de execução e a suíte local. Instale só a ferramenta do projeto que for usar.

| Projeto | Linguagem | Aplicação |
| --- | --- | --- |
| [001 · Hephaestus](001-hephaestus-c/) | C | Arena de memória com telemetria |
| [002 · Titan](002-titan-cpp/) | C++ | Simulação de partículas e colisões 2D |
| [003 · Aegis](003-aegis-rust/) | Rust | Integridade SHA-256 e auditoria local |
| [004 · Hermes](004-hermes-go/) | Go | Mensageria HTTP concorrente persistente |
| [005 · Midas](005-midas-ruby/) | Ruby | Faturamento em centavos e regras de desconto |
| [006 · Vulcan](006-vulcan-zig/) | Zig | Armazenamento persistente chave–valor |
| [007 · Daedalus](007-daedalus-asm/) | Assembly | Biblioteca matemática x86-64 |
| [008 · Pulse](008-pulse-kotlin/) | Kotlin | Diagnóstico Android sem permissões declaradas |
| [009 · Imperium](009-imperium-java/) | Java | Estoque e transferências entre depósitos |
| [010 · Nexum](010-nexum-typescript/) | TypeScript | Editor e visualizador de arquitetura |
| [011 · Hydra](011-hydra-elixir/) | Elixir | Pub/sub em tempo real com recuperação supervisionada |
| [012 · Logos](012-logos-haskell/) | Haskell | Expressões racionais e regras de comparação |
| [013 · Athena](013-athena-julia/) | Julia | Simulação estatística e intervalo de confiança |
| [014 · Chronos](014-chronos-lua/) | Lua | Eventos, missões e NPCs determinísticos |
| [015 · Gaia](015-gaia-python/) | Python | Agregação climática mensal e anomalias |

O [workflow](../.github/workflows/polyglot.yml) roda as suítes por projeto e por linguagem. As aplicações de terminal usam Debian 13 no CI. O Android usa o SDK em um runner Ubuntu, sem emulador. Consulte os [resultados e limites da verificação local](VERIFICACAO.md).

A [licença MIT](LICENSE) cobre os arquivos da operação.

## Experimento integrado

O [roteiro de auditoria climática](experiments/climate-audit/) conecta Gaia, Hermes e Aegis. O teste verifica persistência após reinício e detecta uma alteração de um byte, mesmo quando os dados JSON continuam equivalentes.

## Ferramentas 016–025

| Projeto | Linguagem | Aplicação |
| --- | --- | --- |
| [016 · Prisma](016-prisma-c/) | C | Histograma e percentis de imagens PGM |
| [017 · Kairos](017-kairos-cpp/) | C++ | Agendamento ótimo de intervalos ponderados |
| [018 · Órbita](018-orbita-go/) | Go | Planejamento de dependências em ondas |
| [019 · Balança](019-balanca-ruby/) | Ruby | Conciliação de partidas dobradas |
| [020 · Viaduto](020-viaduto-java/) | Java | Rota de menor custo em grafo direcionado |
| [021 · Vigia](021-vigia-js/) | JavaScript | Agregação de logs NDJSON e estimativa de p95 |
| [022 · Comporta](022-comporta-lua/) | Lua | Simulação de token bucket por chave |
| [023 · Inventário](023-inventario-bash/) | Bash | Manifesto SHA-256 reprodutível de diretórios |
| [024 · Esquema](024-esquema-python/) | Python | Migrações SQLite atômicas com controle de histórico |
| [025 · Sincronia](025-sincronia-perl/) | Perl | Correção de deslocamento e deriva em SRT |

## Navegação por domínio

| Domínio | Ferramentas |
| --- | --- |
| Grafos, simulação e escalonamento | Titan, Athena, Chronos, Kairos, Órbita, Viaduto |
| Dados, observabilidade e regras | Pulse, Gaia, Midas, Balança, Vigia, Comporta, Logos |
| Arquivos, mídia e integridade | Aegis, Prisma, Inventário, Sincronia |
| Estado e mensageria | Hermes, Hydra, Vulcan, Imperium, Esquema |
| Arquitetura e fundamentos | Nexum, Hephaestus, Daedalus |

Consulte o [contrato CLI](CONTRATO-CLI.md) e a [metodologia dos benchmarks](benchmarks/README.md). O CI registra as versões instaladas dos pacotes Debian. Os pacotes disponíveis na distribuição podem receber atualizações entre execuções.

## Ferramentas 026–030 · bancada

| Projeto | Linguagem | Aplicação |
| --- | --- | --- |
| [026 · Pressão](026-pressao-shell/) | Shell | Mede CPU, memória e I/O bloqueados no intervalo PSI local |
| [027 · AVD Preflight](027-avd-preflight-python/) | Python | Verifica pré-requisitos visíveis para uma bancada AVD, sem iniciar emulador |
| [028 · Mediana](028-mediana-python/) | Python | Valida pares balanceados AB/BA e resume diferenças de latência |
| [029 · Rastro de Integração](029-rastro-integracao-node/) | JavaScript | Separa a evidência de CI, deploy e teste funcional |
| [030 · Visibilidade](030-visibilidade-shell/) | Shell | Conta sockets da visão local sem expor endpoints nem atribuir causa |

Execute `sh polyglot/test-bancada.sh` na raiz. Testes sintéticos não
validam Android físico nem inventariam o estado de um computador remoto.
