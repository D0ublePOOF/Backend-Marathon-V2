package board;

import java.util.Map;
import wire.Reply;

final class CapacityRoutes {
    static Reply handle(Desk desk, String method, String path, Map<String, String> fields) {
        if (method.equals("GET") && path.equals("/board/occupancy")) return desk.occupancy();
        if (!path.equals("/board/capacity")) return null;
        return switch (method) {
            case "GET" -> desk.capacity(CapacityRequest.lane(fields));
            case "POST" -> desk.capacity(CapacityRequest.read(fields));
            default -> Reply.error(404, "unknown_route");
        };
    }
}
