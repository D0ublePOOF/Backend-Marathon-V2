#include "seal.hpp"
#include <string>

std::int64_t seal(std::istream& input) {
    std::int64_t total = 0;
    std::string kind;
    std::int64_t amount;
    while (input >> kind >> amount) {
        total += amount;
    }
    return total;
}
