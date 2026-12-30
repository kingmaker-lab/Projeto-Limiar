#include "histogram.h"
#include <inttypes.h>
#include <string.h>

int main(int argc, char **argv) {
    int json = argc == 2 && !strcmp(argv[1], "--json");
    if (argc == 2 && !strcmp(argv[1], "--help")) {
        puts("Uso: prisma [--json] < imagem.pgm");
        return 0;
    }
    if (argc == 2 && !strcmp(argv[1], "--version")) {
        puts("prisma 1.1.0");
        return 0;
    }
    if (argc != 1 && !json) {
        fputs("Uso: prisma [--json] < imagem.pgm\n", stderr);
        return 1;
    }
    Histogram histogram;
    if (!histogram_read(stdin, &histogram)) {
        fputs("PGM inválido ou fora dos limites\n", stderr);
        return ferror(stdin) ? 3 : 1;
    }
    unsigned p50 = histogram_percentile(&histogram, 50);
    unsigned p95 = histogram_percentile(&histogram, 95);
    if (json)
        printf("{\"width\":%u,\"height\":%u,\"p50\":%u,\"p95\":%u,\"bins\":[",
               histogram.width, histogram.height, p50, p95);
    else
        printf("width=%u height=%u p50=%u p95=%u\n", histogram.width, histogram.height, p50, p95);
    int first = 1;
    for (unsigned i = 0; i <= histogram.maximum; i++) {
        if (!histogram.bins[i]) continue;
        if (json) printf("%s[%u,%" PRIu64 "]", first ? "" : ",", i, histogram.bins[i]);
        else printf("%u,%" PRIu64 "\n", i, histogram.bins[i]);
        first = 0;
    }
    if (json) puts("]}");
    return fflush(stdout) == EOF || ferror(stdout) ? 3 : 0;
}
