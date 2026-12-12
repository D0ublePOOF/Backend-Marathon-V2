package board;

import java.util.Map;
import wire.Business;

record CapacityRequest(String lane, int limit) {
    static String lane(Map<String, String> fields) {
        String name = LaneKey.of(fields.get("lane"));
        if (name.isEmpty()) throw new Business(400, "lane_required");
        return name;
    }

    static CapacityRequest read(Map<String, String> fields) {
        String value = fields.getOrDefault("limit", "");
        if (!value.matches("[0-9]+")) throw new Business(400, "invalid_limit");
        try {
            return new CapacityRequest(lane(fields), Integer.parseInt(value));
        } catch (NumberFormatException e) {
            throw new Business(400, "invalid_limit");
        }
    }
}
