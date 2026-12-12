package board;

import java.util.Map;
import wire.Business;
import wire.Reply;

final class HandheldRelay {
    private static long number(String scan) {
        if (scan == null || !scan.matches("(IN|OUT):[1-9][0-9]*")) throw new Business(400, "bad_slip");
        return Long.parseLong(scan.substring(scan.indexOf(':') + 1));
    }

    static Reply submit(Desk desk, Map<String,String> fields) {
        return desk.relay(number(fields.get("first")), number(fields.get("second")));
    }
}
