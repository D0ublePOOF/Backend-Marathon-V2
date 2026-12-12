package office.wire;

import java.util.Map;

public record Reply(int status, Object body) {
    public static Reply error(int status, String message) {
        return new Reply(status, Map.of("error", message));
    }
}
