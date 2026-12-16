# Android · verificação offline de assinatura do AAB

Utilitário independente para verificar a assinatura do **conteúdo de um Android App Bundle** contra um certificado público esperado. Não instala nem executa o aplicativo, não gera ou publica release e não precisa dos segredos do assinante. Não contém código da Academy.

## Uso

Em ambiente com JDK 17 ou superior, mantenha o AAB e o certificado público esperado em DER. Obtenha o certificado por um canal confiável independente do bundle. Aceitar o certificado que acompanha um arquivo desconhecido não prova a identidade do assinante.

```sh
java mobile/android/aab-verification/verify_aab_signing.java arquivo.aab assinante-esperado.der
```

O programa lê o conteúdo de cada entrada até o fim para que o JDK valide a assinatura realmente presente. Exige um único assinante por entrada, igual ao certificado esperado, e verifica a presença de `BundleConfig.pb` e do manifesto do módulo base. Diretórios e entradas do formato JAR reservadas aos metadados da assinatura não são conteúdo do app.

Em Termux, o mesmo comando só se aplica se o seu ambiente tiver um **JDK 17+** com suporte à execução de código-fonte Java. Não foi testado no Termux nem em aparelho/emulador Android. Para um APK, este verificador de AAB não se aplica: confira SHA-256 com uma referência de origem confiável e use o `apksigner` do Android SDK para a assinatura do APK.

## Evidência reproduzível

```sh
python3 -B -m unittest discover -s mobile/android/aab-verification -p 'test_*.py' -v
```

Em Linux isolado com Python 3.12 e OpenJDK 21, os quatro cenários com conteúdo fictício e certificados descartáveis passaram:

- AAB sintético com quatro entradas de conteúdo e a assinatura esperada: aceito.
- AAB sintético sem assinatura: recusado.
- AAB sintético com certificado diferente: recusado.
- Arquivo assinado sem manifesto do módulo base: recusado.

A confirmação de assinatura não avalia segurança, funcionalidade ou compatibilidade do aplicativo, não substitui `bundletool` e não atesta o APK servido pelo Google Play. Não houve build Android novo, uso de material de produção ou publicação.

Referências: [verificação JAR no Java 17](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/jar/JarFile.html) e [metadados de assinante por entrada](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/jar/JarEntry.html#getCodeSigners()).
