package dispatch;

import java.util.Map;
import wire.Json;

final class DeliveryPacket {
    static String encode(Job job) {
        return Json.encode(Map.of("id", job.id, "ref", job.notice.ref(), "topic", job.notice.topic(),
            "tenant", job.notice.tenant(), "attempt", AttemptNumber.next(job.history)));
    }
}
