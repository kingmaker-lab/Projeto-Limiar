# Pré-verificação de bancada AVD

Inventaria pré-requisitos visíveis num host Linux para a montagem de uma bancada descartável com Android Virtual Device (AVD). Não executa os utilitários, não provisiona Android e não toca no aparelho.

## Executar

Python 3.10+, sem bibliotecas externas. A partir deste diretório:

```sh
python3 -I -B main.py
python3 -B -m unittest -v
```

O JSON informa a presença de executáveis no PATH sem revelar caminhos encontrados e classifica `/dev/kvm` somente por metadados e consulta de acesso. `metadata-access-ok` **não** garante que abrir o dispositivo, inicializar KVM ou iniciar um AVD funcionará. Um utilitário ausente no PATH pode existir em outro local. Não há coleta de identificadores, rede nem execução de SDK/ADB, e este relatório não testa Android, Termux ou desempenho.

Para verificar o ambiente no próprio Termux, use a [trilha específica do Projeto Limiar](https://github.com/kingmaker-lab/Projeto-Limiar/tree/main/mobile/android/termux-preflight).

Licença [MIT](../LICENSE).
