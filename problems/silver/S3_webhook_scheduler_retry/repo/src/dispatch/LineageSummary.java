package dispatch;

import java.util.List;
import java.util.Map;

final class LineageSummary {
    static Map<String, Object> read(List<Long> ids, Map<Long, Job> jobs) {
        int attempts = ids.stream().map(jobs::get).mapToInt(job -> job.history.size()).sum();
        return Map.of("root", ids.getFirst(), "jobs", ids, "attempts", attempts,
            "latest_state", jobs.get(ids.getLast()).state);
    }
}
