#include "verify-calendar.hpp"
#include <nlohmann/json.hpp>
#include <algorithm>
#include <string>
#include <vector>

using nlohmann::json;

std::string calendar_reply(const std::string& line) {
    const auto request = json::parse(line);
    const auto cursor = request.at("cursor").get<std::string>();
    auto rows = request.at("rows");
    std::stable_sort(rows.begin(), rows.end(), [](const json& a, const json& b) {
        return a.at("due").get<int>() < b.at("due").get<int>();
    });
    return json{{"cursor",cursor},{"rows",rows}}.dump();
}
