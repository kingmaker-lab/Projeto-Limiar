# Visibilidade · sockets locais sem exposição

Contagem defensiva de entradas nas tabelas TCP/TCP6 e UDP/UDP6 do
namespace de rede visto pelo processo. Somente leitura, sem root, sem rede,
sem sondagem e sem arquivos gravados. A saída não inclui endereços, portas,
PIDs, usuários, inodes ou linhas da tabela. TCP conta estados estabelecido,
escuta e demais; UDP informa só o total. As tabelas não são lidas atomicamente.

```sh
sh visibility.sh --json
sh test.sh
```

Uma tabela legível com só o cabeçalho é uma leitura zero. Fonte ausente,
malformada ou acima de 20.000 entradas é `null`, nunca zero. Uma tabela com
zero entradas não demonstra que o host está isolado ou seguro, e não prova
que não houve conexões breves. Em um contêiner, a saída não representa a rede
do host. Não detecta sequestro de sessão ou origem inesperada por si só.

Códigos: 0 se ao menos uma tabela tem leitura; 1 para argumento inválido;
2 quando nenhuma tabela pode ser interpretada. Requer `sh` e POSIX awk
no Linux. `POLYGLOT_PROC_ROOT` permite fixtures locais com caminho absoluto.
Leia a [documentação de procfs](https://man7.org/linux/man-pages/man5/proc_pid_net.5.html)
e os [campos TCP do kernel](https://docs.kernel.org/networking/proc_net_tcp.html).

Licença [MIT](../LICENSE).
