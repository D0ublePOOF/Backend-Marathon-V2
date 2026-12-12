#include "verify-calendar.hpp"
#include <nlohmann/json.hpp>
#include <algorithm>
#include <cstdint>
#include <stdexcept>
#include <string>
#include <unordered_set>

using nlohmann::json;

static std::int64_t deadline(const json& row) {
    const auto& due = row.at("due");
    if (!due.is_number_integer()) throw std::invalid_argument("deadline must be integral");
    const auto amount = due.get<std::int64_t>();
    if (amount < 0 || amount > 253402300799LL) throw std::invalid_argument("deadline outside window");
    return amount;
}

std::string calendar_reply(const std::string& line) {
    const auto request = json::parse(line);
    const auto& cursor = request.at("cursor").get_ref<const std::string&>();
    auto rows = request.at("rows");
    if (!rows.is_array() || rows.size() > 72 || cursor.empty()) {
        throw std::invalid_argument("calendar frame range");
    }
    std::unordered_set<std::string> months;
    for (const auto& row : rows) {
        const auto& period = row.at("period").get_ref<const std::string&>();
        if (period.size() != 7 || !months.insert(period).second) throw std::invalid_argument("repeated calendar period");
        (void)deadline(row);
    }
    std::sort(rows.begin(), rows.end(), [](const json& a, const json& b) {
        if (deadline(a) == deadline(b)) return a.at("period") < b.at("period");
        return deadline(a) < deadline(b);
    });
    return json{{"cursor",cursor},{"rows",std::move(rows)}}.dump();
}
