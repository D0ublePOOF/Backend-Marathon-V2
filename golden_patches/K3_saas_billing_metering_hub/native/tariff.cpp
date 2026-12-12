#include "tariff.hpp"
#include <algorithm>
#include <limits>
#include <stdexcept>

static void accumulate(std::int64_t& total, std::int64_t units, std::int64_t rate) {
    const auto available = std::numeric_limits<std::int64_t>::max() - total;
    if (rate != 0 && units > available / rate) throw std::overflow_error("tariff total");
    total += units * rate;
}

std::int64_t charge(std::int64_t units, std::int64_t first, std::int64_t second,
                    std::int64_t rate_a, std::int64_t rate_b, std::int64_t rate_c) {
    const auto base = std::min(units, first);
    const auto middle = std::max<std::int64_t>(0, std::min(units, second) - first);
    const auto tail = std::max<std::int64_t>(0, units - second);
    std::int64_t total = 0;
    accumulate(total, base, rate_a);
    accumulate(total, middle, rate_b);
    accumulate(total, tail, rate_c);
    return total;
}
