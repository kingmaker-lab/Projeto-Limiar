# HIDRA-003 · Encadeamento de duas rodadas

**Projeto Limiar · 01/01/2027 · resultado matemático e verificação exata em dimensões pequenas.** A [nota original 0.1](https://github.com/kingmaker-lab/The-Workshop./blob/2ae931439cfa83deec6c3260e2a23465524351ab/research/cryptography/hidra/PAPER.md) e seu [roteiro](https://github.com/kingmaker-lab/The-Workshop./blob/2ae931439cfa83deec6c3260e2a23465524351ab/research/cryptography/hidra/ROADMAP.md) permanecem intactos. A linha clássica é [Ouroboros Fase II](../../../ouroboros/phase2/README.md). Ainda não há correspondência bit a bit com a rede de 16 bits.

## Proposição: pureza marginal sob duas rodadas e entrada esquerda de base

Sejam `n=2^m`, `G=F₂^m`, `F_f(l,r)=(r,l XOR f(r))` e `F_g` definida analogamente. Para uma entrada normalizada `|l₀> sum_r b_r |r>`, defina `a_r=l₀ XOR f(r)`. Após a primeira rodada o estado é `sum_r b_r |r,a_r>`; após a segunda, `sum_r b_r |a_r,r XOR g(a_r)>`.

Agrupe o suporte por `a`, com peso `p_a=sum_{r:a_r=a}|b_r|²`. A pureza marginal da primeira saída é `P₁=sum_a p_a²`, pois o primeiro registrador conserva r e o segundo possui grupos ortogonais.

Na segunda saída, a linha de amplitudes do primeiro registrador a é o vetor `v_a=sum_{r:a_r=a} b_r |r XOR g(a)>`. A translação é bijetiva, então `||v_a||²=p_a`. A matriz reduzida é Gram dessas linhas:

`P₂=sum_{a,c}|<v_c,v_a>|² = P₁ + sum_{a≠c}|<v_c,v_a>|² ≥ P₁`.

Assim, **para esse tipo de entrada e exatamente duas rodadas canônicas**, a entropia de Rényi-2 de emaranhamento, `−log₂ P`, não aumenta na segunda rodada. A igualdade ocorre quando as linhas com pesos não nulos são mutuamente ortogonais. P₂=1 implica produto, pois o estado global é puro. Não se conclui monotonicidade universal, comportamento após três rodadas ou equivalência da entropia de von Neumann.

## Verificação exaustiva, não amostragem

Entrada esquerda |0>, direita uniforme. Enumeramos todos os pares **ordenados** de funções G→G para m=1 e m=2. As amplitudes são inteiros gaussianos limitados, normalizados por sqrt(n). A pureza é registrada como numerador inteiro sobre n². Verificamos composição/inversa em cada estado da base, norma, fórmula por Gram e uma segunda fórmula de interseções das fibras transladadas. Um auditor separado em Node.js calculou a pureza do **outro** registrador por colunas (mesmo espectro não nulo para estados puros) e reconciliou cada célula da tabela.

| m | Pares ordenados | P₂=P₁ | P₂>P₁ | P₂<P₁ | De emaranhado a produto |
|---:|---:|---:|---:|---:|---:|
| 1 | 16 | 12 | 4 | 0 | 4 |
| 2 | 65.536 | 13.888 | 51.648 | 0 | 4.704 |

Para m=2, são 78,81% com pureza maior e 21,19% sem mudança, **neste conjunto enumerado**, não probabilidades de segurança. Dos 65.536 pares, 5.728 terminaram em produto, incluindo 1.024 que já eram produto na primeira rodada. O conjunto inclui funções constantes, não bijetivas e bijetivas. Foram 1.048.640 verificações de inversa em estados de base somadas nas duas dimensões; isso não transforma os estados de uma cadeia em réplicas estatísticas.

**Controles de dois qubits.** Duas rodadas com f=g=0 compõem a identidade (duas SWAP). Para f=g=id e entrada |0>|+>, a primeira pureza é 1/2 e a segunda 1 (Bell → produto); se g=0 a pureza fica 1/2. Para entrada diferente |+>|0>, f=g=id produz 1→1/2, contraexemplo a uma conclusão universal. A entrada |0>(|0>+i|1>)/sqrt(2) também produz 1/2→1; não confundimos a fase com histograma.

## Reprodução e limites

```sh
python3 -B verify.py > replay.json
cmp results.json replay.json
node crosscheck.mjs
sha256sum -c SHA256SUMS
```

Ambiente de validação: Python 3.12.16 e Node no Linux cloud; foram duas execuções com relatórios idênticos e reconciliação de todas as transições por cálculo independente, sem dependências extras. Não houve medição de desempenho no N4020 ou hardware quântico.

Próximo: HIDRA-004, fixar o mapeamento de bits e comparar o levantamento com o oráculo congelado do Ouroboros na base computacional. A versão de 16 bits/32 bits de chave do Ouroboros é brinquedo de pesquisa, inadequada para confidencialidade real. Pureza, emaranhamento, equivalência de saídas clássicas e difusão não são provas de segurança. Não há reivindicação de segurança pós-quântica, vantagem computacional ou produto pronto. Uma eventual solução real exige especificação, modelo de ameaça, análise pública independente, parâmetros de segurança modernos, autenticação, testes de implementação e auditoria; até lá, usar AEAD estabelecido para dados reais.

