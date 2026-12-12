package dispatch;

import java.util.Map;

record Notice(String tenant, String ref, String topic, long due) {
    static Notice read(Map<String,String> fields) {
        return new Notice(TenantKey.normalize(Fields.need(fields, "tenant")),
                EventKey.normalize(Fields.need(fields, "ref")),
                EventKey.normalize(Fields.need(fields, "topic")), CalendarPolicy.due(WallClock.seconds(Fields.need(fields, "at"))));
    }
}
