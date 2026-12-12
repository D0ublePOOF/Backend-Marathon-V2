package dispatch;

import java.util.Map;
import java.util.TreeMap;

final class ReceiverTotals {
    private int attempts;
    private final Map<Integer,Integer> statuses = new TreeMap<>();

    void add(Attempt attempt) {
        attempts++;
        statuses.merge(attempt.status(), 1, Integer::sum);
    }

    Map<String,Object> view(ReportFilter filter) {
        return Map.of("tenant", filter.tenant(), "day", filter.day(),
            "attempts", attempts, "statuses", statuses);
    }
}
