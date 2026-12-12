package dispatch;

import java.util.List;
import java.util.Map;
import wire.Reply;

final class TraceEnvelope {
    static Reply print(Reply lineage) {
        if (lineage.status() != 200) return lineage;
        Map<?, ?> row = (Map<?, ?>) lineage.body();
        List<?> receipts = (List<?>) row.get("jobs");
        return Reply.ok(Map.of("first", row.get("root"), "receipts", receipts,
            "sent", row.get("attempts"), "state", row.get("latest_state")));
    }
}
