package dispatch;

import java.util.Map;
import wire.Business;

final class Fields {
    static String need(Map<String,String> fields, String key) {
        String value = fields.get(key);
        if (value == null || value.isBlank()) throw new Business(400, "missing_" + key);
        return value;
    }
}
