package board;

import java.util.Map;
import wire.Reply;

final class BoardReports {
    static Reply read(Desk desk, String method, String path, Map<String,String> query) {
        if (!method.equals("GET")) return null;
        return switch (path) {
            case "/board/roster" -> Reply.ok(Map.of("cards", desk.roster(query.get("lane"))));
            case "/board/audit" -> {
                var page = AuditPage.read(query);
                yield Reply.ok(Map.of("events", desk.report(page)));
            }
            default -> null;
        };
    }
}
