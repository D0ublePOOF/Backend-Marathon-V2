package board;

import java.util.LinkedHashMap;
import java.util.Map;

record CapacityView(String lane, Integer limit, long active, Long remaining) {
    Map<String, Object> fields() {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("lane", lane);
        result.put("limit", limit);
        result.put("active", active);
        result.put("remaining", remaining);
        return result;
    }
}
