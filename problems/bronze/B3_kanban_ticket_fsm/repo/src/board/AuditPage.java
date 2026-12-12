package board;

import java.util.Map;
import wire.Business;

record AuditPage(int offset, int limit) {
    static AuditPage read(Map<String,String> query) {
        int offset = Integer.parseInt(query.getOrDefault("offset", "0"));
        int limit = Integer.parseInt(query.getOrDefault("limit", "50"));
        if (offset < 0 || limit < 1 || limit > 200) throw new Business(400, "invalid_audit_page");
        return new AuditPage(offset, limit);
    }
}
