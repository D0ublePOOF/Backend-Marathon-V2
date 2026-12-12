#include "tariff.hpp"
#include <algorithm>

std::int64_t charge(std::int64_t units, std::int64_t first, std::int64_t second,
                    std::int64_t rate_a, std::int64_t rate_b, std::int64_t rate_c) {
    const auto rate = units <= first ? rate_a : (units <= second ? rate_b : rate_c);
    return units * rate;
}
