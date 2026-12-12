package dispatch;

import java.util.ArrayList;
import java.util.Map;

final class JobView {
    static Map<String,Object> project(Job job) {
        var attempts = new ArrayList<Map<String,Object>>(ReceiptHistory.count(job.history));
        for (Attempt attempt : job.history) attempts.add(attempt.view());
        return Map.of("id", job.id, "tenant", job.notice.tenant(), "topic", job.notice.topic(),
            "ref", job.notice.ref(), "due", job.due, "state", job.state,
            "attempts", attempts);
    }
}
