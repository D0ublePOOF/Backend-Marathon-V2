#include "seal.hpp"
#include <limits>
#include <optional>
#include <sstream>
#include <stdexcept>
#include <string>

namespace {
struct Invoice {
    std::int64_t amount;
    bool cancelled;
    bool issue = false;
    bool reversal = false;
};

void close(std::optional<Invoice>& active, std::int64_t& total) {
    if (!active) return;
    Invoice invoice = *active;
    if (!invoice.issue || invoice.reversal != invoice.cancelled) {
        throw std::invalid_argument("incomplete invoice postings");
    }
    if (!invoice.cancelled) {
        if (invoice.amount > std::numeric_limits<std::int64_t>::max() - total) {
            throw std::overflow_error("statement balance");
        }
        total += invoice.amount;
    }
    active.reset();
}
}

std::int64_t seal(std::istream& input) {
    std::optional<Invoice> active;
    std::int64_t total = 0;
    std::string row;
    while (std::getline(input, row)) {
        if (row.empty()) continue;
        std::istringstream fields(row);
        std::string kind, trailing;
        std::int64_t amount;
        if (!(fields >> kind >> amount)) throw std::invalid_argument("posting frame");
        if (kind == "invoice") {
            int cancelled;
            if (amount < 0 || !(fields >> cancelled) || cancelled < 0 || cancelled > 1 || (fields >> trailing)) {
                throw std::invalid_argument("invoice frame");
            }
            close(active, total);
            active = Invoice{amount, cancelled != 0};
            continue;
        }
        if (!active || (fields >> trailing)) throw std::invalid_argument("posting sequence");
        if (kind == "issue" && !active->issue && amount == active->amount) {
            active->issue = true;
        } else if (kind == "void" && active->issue && !active->reversal &&
                   active->cancelled && amount == -active->amount) {
            active->reversal = true;
        } else {
            throw std::invalid_argument("posting does not match invoice");
        }
    }
    close(active, total);
    return total;
}
