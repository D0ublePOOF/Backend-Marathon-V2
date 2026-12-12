package dispatch;

import java.time.DateTimeException;
import java.time.Instant;
import java.util.Map;
import wire.Business;

final class ShiftEnvelope {
    private static int minutes(String value, int minimum) {
        if (value == null || !value.matches("[0-9]{1,5}")) throw new Business(400, "bad_shift");
        int number = Integer.parseInt(value);
        if (number < minimum || number > 10080) throw new Business(400, "bad_shift");
        return number;
    }

    static QuietSlip read(Map<String,String> fields) {
        String startField = fields.get("begins");
        int offset = 0;
        if (fields.containsKey("begins")) {
            if (fields.containsKey("opens") || fields.containsKey("after")) throw new Business(400, "bad_shift");
        } else {
            startField = fields.get("opens");
            offset = minutes(fields.get("after"), 0);
        }
        if (startField == null || startField.isBlank()) throw new Business(400, "bad_shift");
        int length = minutes(fields.get("minutes"), 1);
        try {
            long clock = WallClock.seconds(startField);
            Instant start = Instant.ofEpochSecond(clock).plusSeconds(offset * 60L);
            Instant end = start.plusSeconds(length * 60L);
            return QuietSlip.read(Map.of("tenant", Fields.need(fields, "account"),
                    "topic", Fields.need(fields, "kind"), "ticket", Fields.need(fields, "slip"),
                    "from", start.toString(), "until", end.toString()));
        } catch (DateTimeException error) {
            throw new Business(400, "bad_shift");
        }
    }
}
