# Pré-verificação offline do Termux

Antes de tentar o [verificador de assinatura AAB](../aab-verification/),
rode no próprio Termux, com Python 3.8+ já disponível:

```sh
python3 -I -B preflight.py
```

O resultado é um JSON local. O script só consulta sinais de ambiente e verifica
se `java`, `javac`, `keytool` e `jarsigner` aparecem no PATH, sem executá-los.
Não imprime caminhos, identificadores do aparelho ou valores de variáveis.
Não instala pacotes, não usa rede, armazenamento compartilhado, ADB ou Termux:API
e não altera o aparelho.

| Código de saída | Significado |
| --- | --- |
| 0 | Layout padrão do Termux detectado; todos os comandos foram encontrados no prefixo. |
| 1 | Layout padrão detectado, mas pelo menos um comando não foi encontrado ou aponta para fora do prefixo. |
| 2 | Layout padrão do Termux não confirmado. O JSON distingue indícios de Android sem Termux, prefixo Termux sem indícios de Android e ausência de ambos. |

Se um comando encontrado fora do prefixo esconder outro executável válido
dentro de `$PREFIX/bin` (prefixo identificado pelo Python), o relatório marca
`termux-tool-shadowed`. A saída continua sendo 1: a ordem atual do PATH
não seleciona a ferramenta do Termux. Se o alternativo também apontar para
fora do prefixo, o resultado continua sendo `outside-termux-prefix`.

A detecção exige o executável Python no prefixo padrão `com.termux`
e um sinal do Android: indicação no Python ou presença de dois caminhos fixos
do sistema. Um terminal Debian/PRoot, um fork com outro pacote, um perfil
secundário ou um layout não padrão podem cair em “não confirmado”. A detecção
não autentica o ambiente e não distingue aparelho físico de emulador. O
preflight não verifica a versão do Java (17+ exigido pelo verificador), não
valida um AAB e não prova que os comandos encontrados conseguem rodar.

Teste local:

```sh
python3 -B -m unittest -v
```

Evidência: oito testes em Linux, com layouts sintéticos e uma execução real
da CLI em Linux comum (controle negativo). Não houve teste em Android físico,
emulador nem Termux; o próximo passo é rodar a CLI em um Termux padrão e
confirmar o resultado com e sem o JDK no PATH.

Referências: [layout oficial do Termux](https://github.com/termux/termux-packages/wiki/Termux-file-system-layout)
e [documentação do Python sobre sys](https://docs.python.org/3.13/library/sys.html#sys.getandroidapilevel).
