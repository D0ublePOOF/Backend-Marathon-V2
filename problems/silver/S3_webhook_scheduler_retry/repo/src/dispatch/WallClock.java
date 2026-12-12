package dispatch;

import java.time.*;

final class WallClock {
    static long seconds(String report) {
        return InstantParser.epoch(report);
    }
}
