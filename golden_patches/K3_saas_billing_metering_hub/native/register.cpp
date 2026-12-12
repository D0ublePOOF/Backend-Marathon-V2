#include "tariff.hpp"
#include "review.hpp"
#include "seal.hpp"
#include "verify-calendar.hpp"
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>

static std::int64_t quote(const std::string& line) {
    std::istringstream fields(line);
    std::int64_t units, a, b, r1, r2, r3;
    std::string trailing;
    if (!(fields >> units >> a >> b >> r1 >> r2 >> r3) || (fields >> trailing)) {
        throw std::invalid_argument("rate frame");
    }
    if (units < 0 || a < 0 || b <= a || r1 < 0 || r2 < 0 || r3 < 0) {
        throw std::invalid_argument("rate range");
    }
    return charge(units, a, b, r1, r2, r3);
}

static std::string review_input(std::istream& input, std::size_t count) {
    std::string row, set;
    for (std::size_t position = 0; position < count; position++) {
        if (!std::getline(input, row)) throw std::invalid_argument("incomplete review");
        set.append(row);
        set.push_back('\n');
    }
    return set;
}

static int register_loop(std::istream& input, std::ostream& output) {
    std::string line;
    while (std::getline(input, line)) {
        std::istringstream fields(line);
        std::string sequence, command;
        if (!(fields >> sequence >> command)) return 2;
        try {
            if (command == "calendar") {
                std::string body;
                std::getline(fields, body);
                const auto answer = calendar_reply(body);
                output << sequence << " OK " << answer << '\n' << std::flush;
                continue;
            }
            std::int64_t result;
            if (command == "quote") {
                std::string remainder;
                std::getline(fields, remainder);
                result = quote(remainder);
            } else if (command == "review" || command == "seal") {
                std::size_t lines;
                std::string trailing;
                if (!(fields >> lines) || lines > 1'000'000 || (fields >> trailing)) return 2;
                std::istringstream records(review_input(input, lines));
                result = command == "review" ? review(records) : seal(records);
            } else {
                throw std::invalid_argument("unknown command");
            }
            output << sequence << " OK " << result << std::endl;
        } catch (const std::overflow_error&) {
            output << sequence << " ERR overflow" << std::endl;
        } catch (const std::invalid_argument&) {
            output << sequence << " ERR input" << std::endl;
        } catch (const std::exception&) {
            output << sequence << " ERR input" << std::endl;
        }
    }
    return 0;
}

int main(int argc, char** argv) {
    if (argc == 2 && std::string(argv[1]) == "--stream") return register_loop(std::cin, std::cout);
    std::string line;
    if (!std::getline(std::cin, line)) return 2;
    try {
        if (line == "calendar") {
            std::string payload;
            if (!std::getline(std::cin, payload)) return 2;
            std::cout << calendar_reply(payload) << '\n';
            return 0;
        }
        const auto amount = line == "review" ? review(std::cin) :
            (line == "seal" ? seal(std::cin) : quote(line));
        std::cout << amount << '\n';
        return 0;
    } catch (const std::invalid_argument&) {
        return 2;
    } catch (const std::overflow_error&) {
        return 3;
    }
}
