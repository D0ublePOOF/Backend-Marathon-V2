package dispatch;

import java.time.Instant;
import java.util.Map;

record AdvanceRequest(long at) {
    static AdvanceRequest read(Map<String,String> fields) {
        return new AdvanceRequest(Instant.parse(Fields.need(fields, "at")).getEpochSecond());
    }
}
