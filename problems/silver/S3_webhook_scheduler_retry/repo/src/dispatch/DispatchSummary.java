package dispatch;

import java.util.Map;

final class DispatchSummary {
    static Map<String,Object> count(int count) { return Map.of("dispatched", count); }
}

