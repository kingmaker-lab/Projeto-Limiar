# Hélios EXP-002 — pacote do piloto publicado

Arquivo original Helios-EXP-002-piloto.zip SHA-256 `07db37d4372e83f04207552647c51a9a3ee68ab3b8bf01b3a7bc4f09f6092b63`. Os arquivos do pacote foram preservados byte a byte; somente os dois JSONL brutos foram representados por 44 linhas gzip separadas, em ordem original. O manifesto original não foi alterado.

Para reconstruir e validar em um checkout local:

```sh
python3 restore_raw.py
sha256sum -c SHA256SUMS
python3 -m unittest -v test_experiment
```

O relatório original está em [README.md](README.md); [desenho](../exp-002/README.md) e [auditoria complementar](../exp-002-auditoria-leituras/README.md) permanecem independentes. Resultado exploratório sem validação no N4020. 24 hashes do pacote e 12 testes verificados; a recomposição gzip coincide com o hash original. A página do portal e seu integrador foram testados isoladamente para navegação, preservação dos três HTML precedentes e inserção idempotente do link.
