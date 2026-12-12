package dispatch;

import java.util.Map;
import wire.Reply;

final class ReplayRoutes {
    static Reply handle(DispatchBook book, String method, String path, Map<String, String> fields) {
        if (method.equals("GET") && path.equals("/v1/trace")) {
            long id = ReceiptId.read(Map.of("id", Fields.need(fields, "receipt"))).serial();
            return TraceEnvelope.print(book.lineage(id));
        }
        if (method.equals("GET") && path.equals("/outbox/lineage")) {
            return book.lineage(ReceiptId.read(fields).serial());
        }
        if (!method.equals("POST")) return null;
        return switch (path) {
            case "/outbox/replay" -> book.replay(ReplayRequest.read(fields));
            case "/v1/resend" -> book.replay(ResendEnvelope.read(fields));
            default -> null;
        };
    }
}
