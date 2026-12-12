package board;

import java.util.Map;
import wire.Business;

final class OldDesk {
    static String state(String input) {
        String state = Map.of("backlog","open", "working","active", "closed","done").get(input);
        if (state == null) throw new Business(400,"unknown_column");
        return state;
    }
}
