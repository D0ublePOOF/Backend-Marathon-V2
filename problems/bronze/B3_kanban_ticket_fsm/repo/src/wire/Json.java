package wire;

import java.util.*;
import java.util.stream.Collectors;

public final class Json {
    private static String quote(String s) {
        StringBuilder out = new StringBuilder("\"");
        for (char c : s.toCharArray()) {
            switch (c) {
                case '"' -> out.append("\\\"");
                case '\\' -> out.append("\\\\");
                case '\n' -> out.append("\\n");
                case '\r' -> out.append("\\r");
                case '\t' -> out.append("\\t");
                default -> { if (c < 32) out.append(String.format("\\u%04x", (int)c)); else out.append(c); }
            }
        }
        return out.append('"').toString();
    }

    public static String encode(Object value) {
        if (value == null || value instanceof Number || value instanceof Boolean) return String.valueOf(value);
        if (value instanceof Map<?,?> m) return m.entrySet().stream()
            .map(e -> quote(e.getKey().toString()) + ":" + encode(e.getValue())).collect(Collectors.joining(",", "{", "}"));
        if (value instanceof Collection<?> c) return c.stream().map(Json::encode).collect(Collectors.joining(",", "[", "]"));
        return quote(value.toString());
    }
}
