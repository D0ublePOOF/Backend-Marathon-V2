package dispatch;

import java.util.Map;
import java.util.List;

final class JobView {
    static Map<String,Object> project(Job job) {
        return Map.of("id", job.id, "tenant", job.notice.tenant(), "topic", job.notice.topic(),
            "ref", job.notice.ref(), "due", job.due, "state", job.state,
            "attempts", List.copyOf(job.history.stream().map(Attempt::view).toList()));
    }
}

