package dispatch;

import java.util.Map;

record Attempt(int number, long time, int status) {
    Map<String,Object> view() { return Map.of("number", number, "at", time, "status", status); }
}
