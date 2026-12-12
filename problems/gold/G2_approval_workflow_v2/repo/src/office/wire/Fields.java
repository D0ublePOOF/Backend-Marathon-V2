package office.wire;

import java.util.*;

public final class Fields {
    @SuppressWarnings("unchecked")
    public static Map<String,Object> object(Object value) {
        if (!(value instanceof Map<?,?>)) throw new IllegalArgumentException("Expected an object");
        return (Map<String,Object>) value;
    }

    public static String text(Map<String,Object> fields, String key) {
        if (!(fields.get(key) instanceof String s) || s.isBlank()) throw new IllegalArgumentException("Missing " + key);
        return s;
    }

    public static List<String> strings(Object value) {
        if (!(value instanceof List<?> list)) throw new IllegalArgumentException("Expected a list");
        return list.stream().map(entry -> {
            if (!(entry instanceof String s)) throw new IllegalArgumentException("Expected text");
            return s;
        }).toList();
    }
}
