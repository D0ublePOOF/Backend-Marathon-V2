package dispatch;

import java.time.OffsetDateTime;

final class InstantParser {
    static long epoch(String value) { return OffsetDateTime.parse(value).toInstant().getEpochSecond(); }
}

