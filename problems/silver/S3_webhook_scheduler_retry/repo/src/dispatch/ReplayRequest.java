package dispatch;

import java.util.Map;

record ReplayRequest(long source, String ticket, long due) {
    static ReplayRequest read(Map<String, String> fields) {
        long source = ReceiptId.read(fields).serial();
        String ticket = Fields.need(fields, "ticket").strip();
        long due = WallClock.seconds(Fields.need(fields, "at"));
        return new ReplayRequest(source, ticket, due);
    }
}
