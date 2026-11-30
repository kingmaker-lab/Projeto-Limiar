#define _XOPEN_SOURCE 700
#include <errno.h>
#include <stdint.h>
#include <unistd.h>

/* FNV-1a de blocos consecutivos, inclusive ao dar a volta no arquivo. */
int digest_batch(int fd, int first, int count, int blocks, uint32_t *out)
{
    unsigned char buf[32768];
    for (int j = 0; j < count; ++j) {
        off_t base = (off_t)((first + j) % blocks) * sizeof(buf);
        size_t used = 0;
        while (used < sizeof(buf)) {
            ssize_t n = pread(fd, buf + used, sizeof(buf) - used, base + used);
            if (n < 0 && errno == EINTR) continue;
            if (n <= 0) return -1;
            used += (size_t)n;
        }
        uint32_t h = UINT32_C(2166136261);
        for (size_t i = 0; i < sizeof(buf); ++i)
            h = (h ^ buf[i]) * UINT32_C(16777619);
        out[j] = h;
    }
    return 0;
}
