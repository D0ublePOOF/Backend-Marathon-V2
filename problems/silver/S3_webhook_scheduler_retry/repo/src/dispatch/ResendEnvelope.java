package dispatch;

import java.util.Map;

final class ResendEnvelope {
    static ReplayRequest read(Map<String, String> fields) {
        return ReplayRequest.read(Map.of("id", Fields.need(fields, "receipt"),
            "ticket", Fields.need(fields, "slip"), "at", Fields.need(fields, "when")));
    }
}
