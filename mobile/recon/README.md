# Recon offline · Inventário de escopo pelo celular

*Projeto Limiar · Do Termux a Bug Hunter*

Execute `sh pratica.sh` para rodar as dez ferramentas com o Caderno. O [tutorial](TUTORIAL.md) mostra como revisar os resultados e usar cada ferramenta separadamente.

O [fluxo de entrega](TUTORIAL.md#prepare-uma-entrega-verificável) reúne os arquivos escolhidos com manifesto SHA-256 e verifica a cópia depois da transferência.

Ferramenta de linha de comando para organizar URLs que você já coletou. Compara as origens com uma lista de escopo declarada por você, remove duplicatas e produz um inventário JSON. Funciona sem conexão depois que os arquivos e o Python estiverem instalados. A ferramenta lê apenas arquivos locais.

## Executar no Android com Termux

Requer Python 3.9 ou posterior. No Termux, baixe o repositório e abra a pasta da ferramenta:

```sh
pkg install git python
git clone https://github.com/kingmaker-lab/Projeto-Limiar.git limiar-recon
cd limiar-recon
if [ ! -f mobile/recon/recon.py ]; then
    git switch feat/mobile-recon
fi
cd mobile/recon
```

Execute o exemplo:

```sh
python3 recon.py --scope escopo.exemplo.txt --urls urls.exemplo.txt
```

O exemplo classifica quatro origens. Duas correspondem à lista. HTTP e HTTPS são origens diferentes, assim como um domínio e seu subdomínio. Para salvar o resultado, acrescente `> inventario.json`. Execute os testes com `python3 -m unittest -v`.

## Usar com seu próprio inventário

1. Crie `escopo.txt` com uma origem HTTP ou HTTPS por linha, conforme a política atual do programa. Inclua a porta quando o programa definir uma porta específica.
2. Crie `urls.txt` com uma URL por linha. Linhas vazias e comentários iniciados com `#` são aceitos nos dois arquivos. Evite guardar URLs com segredos nos arquivos de entrada.
3. Execute `python3 recon.py --scope escopo.txt --urls urls.txt`. Revise `matched` e `unmatched` antes de usar o inventário.

A saída conserva somente esquema, host e porta. Caminho, parâmetros e fragmento são descartados. A correspondência é exata após a normalização da origem, incluindo a remoção de portas padrão. Uma entrada inválida interrompe a exportação e informa arquivo e linha.

Se uma regra usa curingas, caminhos ou restrições de técnica, confira a política manualmente. `matched` indica correspondência com o arquivo fornecido. A autorização depende das regras do programa.

## Levar o inventário para o relatório

Gere um caderno em Markdown para abrir no editor de notas do celular:

```sh
python3 recon.py --scope escopo.txt --urls urls.txt --format markdown > caderno.md
```

Preencha o link da política e a data da consulta. Use as caixas para marcar as origens que você já revisou na política. Quando tiver uma observação, preencha o que esperava ver, o que observou e qual evidência sustenta a conclusão. Esse registro pode ser usado como rascunho do relatório no canal indicado pelo programa.

Para experimentar o fluxo inteiro com dados fictícios, use os dois arquivos de exemplo e escreva um relato com o [exercício do Caderno](https://github.com/kingmaker-lab/Projeto-Limiar/blob/f9ec420a3d4d45cf0a9d949c1adc1e0e613e29ff/mobile/bug-bounty/README.md).

## Explorador passivo de endpoints

Use `endpoints.py` para conferir quais rotas e métodos já estão declarados em um arquivo OpenAPI **3.0 ou 3.1 em JSON**. Na mesma pasta:

```sh
python3 endpoints.py openapi.exemplo.json
python3 endpoints.py openapi.exemplo.json --format json > endpoints.json
```

O exemplo do Caderno lista três operações. `POST` e `GET` na mesma rota aparecem separadamente, e parâmetros como `{id}` ficam no formato documentado. Com um arquivo próprio, substitua `openapi.exemplo.json` pelo caminho local.

A ferramenta lê apenas `paths` do arquivo fornecido. Ela mantém referências `$ref` como pendências, sem abri-las. A lista descreve o contrato documentado, e o programa de bug bounty define separadamente quais ativos e atividades fazem parte do escopo.

## Importação de inventários e URLs históricas

O [tutorial](TUTORIAL.md#aproveite-inventários-que-já-estão-no-celular) inclui dois comandos de `inventario.py` para usar JSONL já coletado e agrupar caminhos de URLs históricas pela lista de origens.
