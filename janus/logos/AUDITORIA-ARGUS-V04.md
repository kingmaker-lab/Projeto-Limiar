# JAN-001 · LOGOS — auditoria inicial do tokenizador

**Estado:** recorte de proveniência e reprodução concluído. Isso não encerra LOGOS nem estabelece a referência da avaliação semântica.

## Proveniência

O [registro de lançamento do ARGUS v0.4](https://github.com/kingmaker-lab/The-Workshop./blob/3aca452b88a191972256b27b1151f4fc3699dd0c/argus/docs/RELEASE_GATE_V04_2026-11-09.md) identifica o [commit de integração `10c1e4d`](https://github.com/kingmaker-lab/The-Workshop./commit/10c1e4d0d0686b1d63d7c88029ba4d691c961546). Nessa revisão, o ARGUS defensivo normaliza eventos de log e avalia regras. A [função de normalização](https://github.com/kingmaker-lab/The-Workshop./blob/10c1e4d0d0686b1d63d7c88029ba4d691c961546/argus/core/normalizer.py) não segmenta português. O [analisador de condições Sigma](https://github.com/kingmaker-lab/The-Workshop./blob/10c1e4d0d0686b1d63d7c88029ba4d691c961546/argus/detection/sigma_subset.py#L79-L96) tokeniza uma gramática de regras, não texto livre. Não foi localizado um tokenizador de linguagem nesse escopo de origem.

Na mesma revisão, o [README da vitrine HeartAI](https://github.com/kingmaker-lab/The-Workshop./blob/10c1e4d0d0686b1d63d7c88029ba4d691c961546/IA/Heart/site/README.md) explica que o antigo caminho `site/argus` preserva outra nomenclatura. O [JavaScript legado](https://github.com/kingmaker-lab/The-Workshop./blob/10c1e4d0d0686b1d63d7c88029ba4d691c961546/IA/Heart/site/argus/argus.js), blob Git `83f31cce1437b8e6bd296102a4b17eb65e00df2e`, é o demonstrador **HEART_003**: bytes UTF-8 e merges BPE sobre um corpus fixo e pequeno. É separado do [tokenizador Python do Heart](https://github.com/kingmaker-lab/The-Workshop./blob/10c1e4d0d0686b1d63d7c88029ba4d691c961546/IA/Heart/heart/neural/tokenizer.py), que tem outro contrato de treino e persistência. As duas implementações não são intercambiáveis.

A revisão inspecionada não apresenta licença específica junto a `argus/` ou `IA/Heart/`, nem licença de raiz identificada na árvore. Visibilidade do repositório não estabelece licença. A evidência registra resultados e instruções, sem copiar a implementação de origem. A adoção do código fica pendente de confirmação de licença e de qual implementação se pretendia usar.

## Reprodução e observações

Executei duas vezes o blob do demonstrador, em Node v24.24.0, ICU 78.3, colação padrão `en-US`, em ambiente isolado, sem navegador, rede ou textos privados. O código JS foi executado sem modificações, usando uma interface DOM mínima. Foram registrados `28` merges; as duas saídas completas coincidiram. As entradas são artificiais. O agrupamento do corpus fixo usa `localeCompare`; não verifiquei reprodutibilidade em outras versões ou localidades.

| Entrada | Pontos de código | Bytes UTF-8 | Tokens |
| --- | ---: | ---: | ---: |
| `inteligencia inteligencia`, presente no corpus da demo | 25 | 25 | 3 |
| `ação` em NFC | 4 | 6 | 6 |
| `ação` em NFD (cedilha e til combinantes) | 6 | 8 | 8 |
| `AÇÃO` | 4 | 6 | 6 |
| `acao` | 4 | 4 | 4 |
| `d'água` | 6 | 7 | 7 |
| `d’água` | 6 | 9 | 9 |
| `do livro` | 8 | 8 | 8 |
| `de o livro` | 10 | 10 | 10 |
| `coração 🦊` | 9 | 14 | 13 |

- A expansão de cada token pelo vocabulário/merges recuperou os bytes da entrada em **10/10 casos**. É uma verificação independente de preservação; o demonstrador não disponibiliza um decodificador.
- As formas NFC e NFD normalizam para a mesma grafia, mas geraram sequências distintas no código original. Caixa, acentos, tipo de apóstrofo e contração também não foram unificados nas comparações. IDs distintos não medem equivalência linguística nem relações entre termos.
- O caso do corpus comprimiu 25 bytes em três tokens. Isso serve como controle de funcionamento. Nos outros exemplos os acentos e o emoji foram preservados em bytes, sem exigir token desconhecido; oito desses nove exemplos não comprimiram. Não é uma amostra representativa de português.

Saída integral: [JSON com entradas identificadas e IDs de tokens](evidence/heart003-tokenizacao-pt.json).

## Decisão para LOGOS

O demonstrador legado é um candidato reproduzível para uma **referência de segmentação em bytes**, não uma referência semântica. A origem de um eventual tokenizador de linguagem chamado especificamente “Argus v0.4” permanece por confirmar; o JavaScript não deve ser atribuído ao motor defensivo. Próximo passo: decidir a referência de segmentação e registrar separadamente a referência lexical, política de normalização e divisão anotada por famílias antes de avaliar H1. Não foram medidos F1, latência, memória ou produção de inferências. ARGUS e SHROUD LOGOS não foram alterados.

## Comando de reprodução

Execute a partir de um checkout de `The-Workshop.` que contenha a revisão indicada. Grave apenas a cópia temporária do blob:

```bash
rev=10c1e4d0d0686b1d63d7c88029ba4d691c961546
legacy="$(mktemp)"
trap 'rm -f "$legacy"' EXIT
git show "$rev:IA/Heart/site/argus/argus.js" > "$legacy"
LANG=C.UTF-8 node --input-type=module - "$legacy" <<'NODE'
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import assert from "node:assert/strict";
import vm from "node:vm";

const source = readFileSync(process.argv[2]);
const blob = createHash("sha1").update("blob " + source.length + "\0").update(source).digest("hex");
assert.equal(blob, "83f31cce1437b8e6bd296102a4b17eb65e00df2e");
const element = () => ({ value: "", textContent: "", append() {}, addEventListener() {} });
const names = new Map(["timeline", "input", "output", "stats"].map(id => [id, element()]));
const document = { getElementById: id => names.get(id), createElement: element };
const sandbox = vm.createContext({ document, TextEncoder });
vm.runInContext(source.toString("utf8"), sandbox, { timeout: 1000 });
const merges = vm.runInContext("JSON.stringify(merges)", sandbox, { timeout: 1000 });
const pairs = JSON.parse(merges);
const vocab = Array.from({ length: 256 }, (_, id) => Buffer.from([id]));
for (const [i, [a, b]] of pairs.entries()) vocab[259+i] = Buffer.concat([vocab[a], vocab[b]]);
const cases = [
  ["corpus", "inteligencia inteligencia"],
  ["accent_nfc", "a\u00e7\u00e3o"],
  ["accent_nfd", "ac\u0327a\u0303o"],
  ["accent_upper", "A\u00c7\u00c3O"],
  ["unaccented", "acao"],
  ["apostrophe_ascii", "d'\u00e1gua"],
  ["apostrophe_unicode", "d\u2019\u00e1gua"],
  ["contraction", "do livro"],
  ["expanded", "de o livro"],
  ["emoji", "cora\u00e7\u00e3o \u{1f98a}"],
];
const rows = {};
for (const [id, phrase] of cases) {
  sandbox.auditInput = phrase;
  const tokens = JSON.parse(vm.runInContext("JSON.stringify(encode(auditInput))", sandbox, { timeout: 1000 }));
  const bytes = Buffer.from(phrase);
  assert.deepEqual(Buffer.concat(tokens.map(id => vocab[id])), bytes);
  rows[id] = { codepoints: [...phrase].length, bytes: bytes.length, tokens: tokens.length, ids: tokens };
}
assert.equal(cases[1][1], cases[2][1].normalize("NFC"));
for (const [a, b] of [["accent_nfc","accent_nfd"], ["accent_nfc","accent_upper"],
                      ["accent_nfc","unaccented"], ["apostrophe_ascii","apostrophe_unicode"],
                      ["contraction","expanded"]]) assert.notDeepEqual(rows[a].ids, rows[b].ids);
assert.ok(rows.corpus.tokens < rows.corpus.bytes);
console.log(JSON.stringify({ node: process.version, icu: process.versions.icu,
  locale: new Intl.Collator().resolvedOptions().locale, blob, demo_merges: pairs.length, rows }, null, 2));
NODE
```
