package board;

import java.util.HashMap;
import java.util.Map;

final class LaneCapacity {
    private final Map<String, Integer> limits = new HashMap<>();

    void set(CapacityRequest change) {
        limits.put(change.lane(), change.limit());
    }

    java.util.Set<String> lanes() {
        return limits.keySet();
    }

    boolean permits(String lane, long occupied) {
        Integer limit = limits.get(lane);
        return limit == null || occupied <= limit;
    }

    CapacityView view(String lane, long active) {
        Integer limit = limits.get(lane);
        Long free = limit == null ? null : Math.max(0L, limit - active);
        return new CapacityView(lane, limit, active, free);
    }
}
