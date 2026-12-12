package board;

import java.util.Map;
import java.util.regex.Pattern;
import wire.Business;
import wire.Reply;

final class HandheldRelay {
    private static final Pattern LABEL = Pattern.compile("(IN|OUT):([1-9][0-9]*)");

    private record Scan(String role, long card) {}

    private static Scan read(String raw) {
        var matcher = LABEL.matcher(raw == null ? "" : raw);
        if (!matcher.matches()) throw new Business(400, "bad_slip");
        try {
            return new Scan(matcher.group(1), Long.parseLong(matcher.group(2)));
        } catch (NumberFormatException error) {
            throw new Business(400, "bad_slip");
        }
    }

    static Reply submit(Desk desk, Map<String,String> fields) {
        Scan first = read(fields.get("first"));
        Scan second = read(fields.get("second"));
        if (first.role().equals(second.role())) throw new Business(400, "bad_slip");
        Scan out = first.role().equals("OUT") ? first : second;
        Scan in = first.role().equals("IN") ? first : second;
        return desk.relay(out.card(), in.card());
    }
}
