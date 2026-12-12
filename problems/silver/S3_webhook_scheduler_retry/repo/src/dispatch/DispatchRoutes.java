package dispatch;
import java.util.*;
import wire.*;
public final class DispatchRoutes implements Endpoint {
    private final DispatchBook book = new DispatchBook();
    private final Clockwork clock;
    public DispatchRoutes(Callback callback) { clock = new Clockwork(book, callback); }
    public Reply handle(String method, String path, Map<String,String> fields) {
        if (method.equals("POST") && path.equals("/v1/quiet-shift")) {
            return book.fileQuiet(ShiftEnvelope.read(fields));
        }
        if (method.equals("POST") && path.equals("/outbox/quiet")) {
            return book.fileQuiet(QuietSlip.read(fields));
        }
        if (method.equals("POST") && path.equals("/outbox/reopen")) {
            return book.cancelQuiet(TenantKey.normalize(Fields.need(fields, "tenant")), Fields.need(fields, "ticket").strip());
        }
        if (method.equals("GET") && path.equals("/outbox/plan")) {
            Long at = fields.containsKey("as_of") ? WallClock.seconds(Fields.need(fields, "as_of")) : null;
            return book.plan(ReceiptId.read(fields).serial(), at);
        }
        Reply repair = ReplayRoutes.handle(book, method, path, fields);
        if (repair != null) return repair;
        if (method.equals("GET") && path.equals("/outbox/job")) return book.receipt(ReceiptId.read(fields).serial());
        if (method.equals("GET") && path.equals("/outbox/report")) return book.report(ReportFilter.read(fields));
        if (!method.equals("POST")) return Reply.error(404, "missing_route");
        return switch (path) {
            case "/outbox/notice" -> book.receive(Notice.read(fields));
            case "/v1/envelope" -> book.receive(OldEnvelope.decode(fields));
            case "/outbox/tick" -> clock.tick(AdvanceRequest.read(fields).at());
            default -> Reply.error(404, "missing_route");
        };
    }
}
