#include "amount.h"

int64_t percent_discount(int64_t base, int rate) {
    double fraction = (double)rate / 100.0;
    return (int64_t)((double)base * fraction);
}
