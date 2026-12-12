package dispatch;

import java.util.Map;
import wire.Business;

record QuietSlip(String tenant, String topic, String ticket, long from, long until) {
    static QuietSlip read(Map<String,String> fields) {
        String tenant = TenantKey.normalize(Fields.need(fields, "tenant"));
        String topic = EventKey.normalize(Fields.need(fields, "topic"));
        String ticket = Fields.need(fields, "ticket").strip();
        long from = WallClock.seconds(Fields.need(fields, "from"));
        long until = WallClock.seconds(Fields.need(fields, "until"));
        if (from >= until) throw new Business(400, "bad_window");
        return new QuietSlip(tenant, topic, ticket, from, until);
    }

    Map<String,Object> view(boolean active) {
        return Map.of("tenant", tenant, "topic", topic, "ticket", ticket,
            "from", from, "until", until, "active", active);
    }

    boolean covers(Notice notice) {
        return tenant.equals(notice.tenant()) && topic.equals(notice.topic());
    }
}
