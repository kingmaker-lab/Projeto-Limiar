#include "histogram.h"
#include <ctype.h>
#include <string.h>

static int token(FILE *input, char output[32], int *separator) {
    int c;
    do {
        c = fgetc(input);
        if (c == '#') while (c != '\n' && c != EOF) c = fgetc(input);
    } while (c != EOF && isspace(c));
    if (c == EOF) return ferror(input) ? -1 : 0;
    size_t length = 0;
    while (c != EOF && !isspace(c)) {
        if (length == 31 || c == 0 || c == '#') return -1;
        output[length++] = (char)c;
        c = fgetc(input);
    }
    output[length] = 0;
    if (separator) *separator = c;
    return ferror(input) ? -1 : 1;
}

static int number(FILE *input, unsigned bound, unsigned *result, int *separator) {
    char word[32];
    if (token(input, word, separator) != 1) return 0;
    unsigned value = 0;
    for (size_t i = 0; word[i]; i++) {
        if (word[i] < '0' || word[i] > '9') return 0;
        unsigned digit = (unsigned)(word[i] - '0');
        if (digit > bound || value > (bound - digit) / 10) return 0;
        value = value * 10 + digit;
    }
    *result = value;
    return 1;
}

int histogram_read(FILE *input, Histogram *result) {
    Histogram next = {0};
    char word[32];
    if (token(input, word, NULL) != 1 || (strcmp(word, "P2") && strcmp(word, "P5"))) return 0;
    int binary = !strcmp(word, "P5");
    int separator;
    if (!number(input, 10000, &next.width, NULL) || !next.width ||
        !number(input, 10000, &next.height, NULL) || !next.height ||
        !number(input, 65535, &next.maximum, &separator) || !next.maximum ||
        (binary && separator == EOF)) return 0;
    uint64_t pixels = (uint64_t)next.width * next.height;
    if (pixels > 10000000) return 0;
    for (uint64_t i = 0; i < pixels; i++) {
        unsigned intensity;
        if (binary) {
            int high = fgetc(input);
            if (high == EOF) return 0;
            intensity = (unsigned)high;
            if (next.maximum >= 256) {
                int low = fgetc(input);
                if (low == EOF) return 0;
                intensity = intensity * 256 + (unsigned)low;
            }
            if (intensity > next.maximum) return 0;
        } else if (!number(input, next.maximum, &intensity, NULL)) {
            return 0;
        }
        next.bins[intensity]++;
    }
    if (binary ? fgetc(input) != EOF || ferror(input) : token(input, word, NULL) != 0) return 0;
    *result = next;
    return 1;
}

unsigned histogram_percentile(const Histogram *result, unsigned percent) {
    uint64_t total = (uint64_t)result->width * result->height;
    uint64_t rank = (total * percent + 99) / 100;
    uint64_t accumulated = 0;
    for (unsigned i = 0; i <= result->maximum; i++) {
        accumulated += result->bins[i];
        if (accumulated >= rank && accumulated) return i;
    }
    return result->maximum;
}
