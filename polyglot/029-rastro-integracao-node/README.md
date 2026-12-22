# Rastro de integração

Confere se a versão de um deploy corresponde à revisão testada e se há
resultado de teste funcional vinculado ao mesmo ambiente e à mesma versão.
Aceita metadados normalizados (ver `example.json`), não chama provedores,
não implanta, não verifica autenticidade de registros e não emite identificadores
de versões nem hashes. `ready` só indica o estado de implantação; nunca substitui
o teste funcional. A confirmação é consistência declarada, não validação do site.

```sh
node main.mjs --json < example.json
node --test test.mjs
```

Entrada JSON UTF-8 de até 64 KiB. Campos extras são recusados. `deployment`
e `smoke` aceitam `null` para evidência ausente. Use somente metadados sem
credenciais e não trate esta ferramenta como fonte oficial do provedor.
Códigos de saída: 0 evidência consistente, 1 entrada inválida, 2 evidência
incompleta/inconsistente ou falha registrada, 3 falha de leitura.

Licença [MIT](../LICENSE).
