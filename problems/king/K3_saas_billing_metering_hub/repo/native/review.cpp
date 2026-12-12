#include "review.hpp"
#include <optional>
#include <sstream>
#include <stdexcept>
#include <string>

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
        if (!(fields >> current >> billable)) throw std::invalid_argument("reading");
        if (previous && billable) {
            total += current - *previous;
        }
        previous = current;
    }
    return total;
}
