#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include "amount.h"
#include "rounding.h"

int main(int argc, char **argv) {
    if (argc != 3) return 2;
    char *end;
    errno = 0;
    int64_t base = strtoll(argv[1], &end, 10);
    if (errno || *end || base < 0) return 2;
    long rate = strtol(argv[2], &end, 10);
    if (errno || *end || rate < 0 || rate > 100) return 2;
    printf("%" PRId64 "\n", percent_discount(base, (int)rate));
    return 0;
}
