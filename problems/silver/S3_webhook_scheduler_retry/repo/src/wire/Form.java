package wire;

import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.util.*;

public final class Form {
    public static Map<String,String> read(String raw) {
        Map<String,String> fields = new LinkedHashMap<>();
        if (raw == null || raw.isBlank()) return fields;
        for (String pair : raw.split("&")) {
            String[] kv = pair.split("=", 2);
            fields.put(decode(kv[0]), kv.length == 1 ? "" : decode(kv[1]));
        }
        return fields;
    }
    private static String decode(String s) { return URLDecoder.decode(s, StandardCharsets.UTF_8); }
}
