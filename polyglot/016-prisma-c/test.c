#include "histogram.h"
#include <assert.h>

static int read_bytes(const char *text, size_t size, Histogram *result) {
    FILE *file = tmpfile();
    assert(file);
    assert(fwrite(text, 1, size, file) == size);
    rewind(file);
    int ok = histogram_read(file, result);
    fclose(file);
    return ok;
}

#define READ(text) read_bytes(text, sizeof(text) - 1, &histogram)
int main(void) {
    Histogram histogram;
    assert(READ("P2\n# comment\n2 2\n255\n0 20 20 255\n"));
    assert(histogram.bins[20] == 2 && histogram_percentile(&histogram, 50) == 20);
    assert(histogram_percentile(&histogram, 95) == 255);
    assert(!READ("P2 2 2 255 0 1 2"));
    assert(!READ("P2 1 1 2 3"));
    assert(!READ("P2 1 1 2 2 1"));
    assert(READ("P5\n# raw\n2 1\n255\n" "\x23\x0a"));
    assert(histogram.bins[35] == 1 && histogram.bins[10] == 1);
    assert(READ("P5\n2 1\n65535\n" "\x00\x00\xff\xff"));
    assert(histogram.bins[0] == 1 && histogram.bins[65535] == 1);
    assert(!READ("P5\n2 1\n65535\n" "\x00\x01\xff"));
    assert(!READ("P5\n1 1\n1\n" "\x02"));
    assert(!READ("P5\n1 1\n1\n" "\x00\x00"));
}
