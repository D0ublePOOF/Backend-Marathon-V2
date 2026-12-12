package board;

import wire.*;
import java.util.*;

public final class BoardRoutes implements Endpoint {
    private final Desk desk = new Desk();
    public Reply handle(String method, String path, Map<String,String> f) {
        Reply capacity = CapacityRoutes.handle(desk, method, path, f);
        if (capacity != null) return capacity;
        Reply report = BoardReports.read(desk, method, path, f);
        if (report != null) return report;
        if (method.equals("GET") && path.equals("/board/card")) return desk.lookup(Packets.id(f, "id"));
        if (!method.equals("POST")) return Reply.error(404, "unknown_route");
        return switch (path) {
            case "/v1/relay-slip" -> HandheldRelay.submit(desk, f);
            case "/board/relay" -> desk.relay(Packets.id(f, "out"), Packets.id(f, "in"));
            case "/board/create" -> desk.open(f.get("lane"), f.get("title"));
            case "/board/archive" -> desk.archive(Packets.id(f, "id"));
            case "/board/needs" -> desk.link(Packets.id(f, "id"), Packets.id(f, "needs"));
            case "/board/move" -> desk.move(List.of(Packets.id(f, "id")), f.getOrDefault("state", ""));
            case "/batch/move" -> desk.move(Packets.ids(f.get("ids")), f.getOrDefault("state", ""));
            case "/v1/column" -> {
                MobileCommand move = MobileCommand.read(f);
                yield desk.move(List.of(move.ticket()), move.state());
            }
            default -> Reply.error(404, "unknown_route");
        };
    }
}
