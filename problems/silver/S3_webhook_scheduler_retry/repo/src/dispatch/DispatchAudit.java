package dispatch;

import java.util.*;

final class DispatchAudit {
    private final List<String> rows = new ArrayList<>();
    synchronized void record(long id, int status) { rows.add(id + ":" + status); }
    synchronized List<String> rows() { return List.copyOf(rows); }
}

