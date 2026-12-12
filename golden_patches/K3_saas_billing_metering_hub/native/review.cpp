#include "review.hpp"
#include <optional>
#include <sstream>
#include <stdexcept>
#include <string>
#include <limits>

std::int64_t review(std::istream& frames) {
    std::int64_t total = 0;
    std::optional<int> previous;
    std::string frame;
    while (std::getline(frames, frame)) {
        if (frame.empty()) continue;
        if (frame == "meter") {
            previous.reset();
            continue;
        }
        std::istringstream fields(frame);
        int current, billable;
        std::string trailing;
        if (!(fields >> current >> billable) || current < 0 || current >= 10000 ||
            (billable != 0 && billable != 1) || (fields >> trailing)) {
            throw std::invalid_argument("reading");
        }
        if (previous && billable == 1) {
            const auto movement = (current - *previous + 10000) % 10000;
            if (total > std::numeric_limits<std::int64_t>::max() - movement) {
                throw std::overflow_error("meter volume");
            }
            total += movement;
        }
        previous = current;
    }
    return total;
}
