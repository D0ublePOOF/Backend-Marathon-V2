package office.model;

import java.util.List;
import java.util.Map;

record ArchiveSnapshot(int serial, long revision, List<Map<String,Object>> events,
                       List<Map<String,Object>> ballots, List<Map<String,Object>> attachments) {
    Map<String,Object> view() {
        return Map.of("serial", serial, "revision", revision, "events", events,
            "records", ballots, "attachments", attachments);
    }
}
