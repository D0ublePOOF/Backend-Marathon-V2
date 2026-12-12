#include "amount.h"

int64_t percent_discount(int64_t base, int rate) {
    const int64_t groups = base / 100;
    const int64_t left = base % 100;
    return groups * rate + (left * rate + 50) / 100;
}
