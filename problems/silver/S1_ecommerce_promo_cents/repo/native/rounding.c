#include "rounding.h"
long long half_up_percent(long long base, int rate) {
    if (base <= 0 || rate <= 0) return 0;
    return (base * rate + 50) / 100;
}

