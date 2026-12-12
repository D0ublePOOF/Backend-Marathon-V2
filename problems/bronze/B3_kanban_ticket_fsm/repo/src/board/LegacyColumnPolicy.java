package board;

import java.util.Map;
import wire.Business;

final class LegacyColumnPolicy {
    private static final Map<String,String> COLUMNS = Map.of(
        "backlog", "open", "working", "active", "closed", "done");
    static String translate(String input) {
        String state = COLUMNS.get(input);
        if (state == null) throw new Business(400, "unknown_column");
        return state;
    }
}

