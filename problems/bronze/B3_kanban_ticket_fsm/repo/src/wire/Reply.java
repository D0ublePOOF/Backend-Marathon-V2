package wire;

import java.util.Map;

public record Reply(int status, Object body) {
    public static Reply ok(Object value) { return new Reply(200, value); }
    public static Reply created(Object value) { return new Reply(201, value); }
    public static Reply error(int status, String code) { return new Reply(status, Map.of("error", code)); }
}
