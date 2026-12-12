package office.wire;

import java.math.BigDecimal;
import java.util.*;
import java.util.stream.Collectors;

public final class Json {
    public static Object read(String text) {
        Cursor cursor = new Cursor(text);
        Object result = cursor.value();
        cursor.space();
        if (cursor.index != text.length()) throw new IllegalArgumentException("Trailing JSON data");
        return result;
    }

    public static String write(Object value) {
        if (value == null || value instanceof Boolean || value instanceof Number) return String.valueOf(value);
        if (value instanceof Map<?,?> m) return m.entrySet().stream()
            .map(e -> quote(e.getKey().toString()) + ":" + write(e.getValue())).collect(Collectors.joining(",", "{", "}"));
        if (value instanceof Collection<?> c) return c.stream().map(Json::write).collect(Collectors.joining(",", "[", "]"));
        return quote(value.toString());
    }

    private static String quote(String value) {
        StringBuilder result = new StringBuilder("\"");
        for (char c : value.toCharArray()) {
            switch (c) {
                case '"' -> result.append("\\\"");
                case '\\' -> result.append("\\\\");
                case '\n' -> result.append("\\n");
                case '\r' -> result.append("\\r");
                case '\t' -> result.append("\\t");
                default -> {
                    if (c < 32 || Character.isSurrogate(c)) result.append("\\u%04x".formatted((int) c));
                    else result.append(c);
                }
            }
        }
        return result.append('"').toString();
    }

    private static final class Cursor {
        final String text;
        int index;
        Cursor(String text) { this.text = text; }

        void space() { while (index < text.length() && Character.isWhitespace(text.charAt(index))) index++; }

        boolean take(char c) {
            space();
            if (index >= text.length() || text.charAt(index) != c) return false;
            index++;
            return true;
        }

        Object value() {
            space();
            if (index == text.length()) throw new IllegalArgumentException("Empty JSON value");
            if (take('{')) {
                Map<String,Object> m = new LinkedHashMap<>();
                if (take('}')) return m;
                do {
                    String key = string();
                    if (!take(':')) throw new IllegalArgumentException("Expected colon");
                    m.put(key, value());
                } while (take(','));
                if (!take('}')) throw new IllegalArgumentException("Unclosed JSON object");
                return m;
            }
            if (take('[')) {
                List<Object> a = new ArrayList<>();
                if (take(']')) return a;
                do { a.add(value()); } while (take(','));
                if (!take(']')) throw new IllegalArgumentException("Unclosed JSON array");
                return a;
            }
            if (text.charAt(index) == '"') return string();
            for (String literal : List.of("true", "false", "null")) {
                if (text.startsWith(literal, index)) {
                    index += literal.length();
                    return literal.equals("null") ? null : Boolean.valueOf(literal);
                }
            }
            int start = index;
            while (index < text.length() && "-0123456789+.eE".indexOf(text.charAt(index)) >= 0) index++;
            return new BigDecimal(text.substring(start, index));
        }

        String string() {
            if (!take('"')) throw new IllegalArgumentException("Expected string");
            StringBuilder result = new StringBuilder();
            while (index < text.length()) {
                char c = text.charAt(index++);
                if (c == '"') return result.toString();
                if (c != '\\') { result.append(c); continue; }
                if (index >= text.length()) break;
                char escape = text.charAt(index++);
                result.append(switch (escape) {
                    case '"', '\\', '/' -> escape;
                    case 'b' -> '\b'; case 'f' -> '\f'; case 'n' -> '\n';
                    case 'r' -> '\r'; case 't' -> '\t';
                    case 'u' -> {
                        if (index + 4 > text.length()) throw new IllegalArgumentException("Short escape");
                        char code = (char) Integer.parseInt(text.substring(index, index + 4), 16);
                        index += 4;
                        yield code;
                    }
                    default -> throw new IllegalArgumentException("Unknown escape");
                });
            }
            throw new IllegalArgumentException("Unclosed string");
        }
    }
}
