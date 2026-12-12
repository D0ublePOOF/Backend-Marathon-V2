package board;

import java.util.*;

final class BoardAudit {
    private final List<String> entries = new ArrayList<>();
    synchronized void append(long id, String action) {
        entries.add(id + ":" + action);
    }
    synchronized List<String> snapshot() {
        return List.copyOf(entries);
    }
}

