package office.model;

import office.wire.Failure;
import java.util.*;

public final class DispatchBook {
    private record Entry(Dispatch command, long revision, Map<String,Object> response) {
        Map<String,Object> view() {
            return Map.of("reference", command.reference(), "revision", revision,
                          "decision_count", command.decisions().size());
        }
    }

    private final Map<String,Entry> acknowledged = new LinkedHashMap<>();

    public Map<String,Object> replay(Dispatch command) {
        var entry = acknowledged.get(command.reference());
        if (entry == null) return null;
        if (!entry.command().equals(command)) throw new Failure(409, "Dispatch reference already in use");
        return entry.response();
    }

    public void save(Dispatch dispatch, long revision, Map<String,Object> response) {
        acknowledged.put(dispatch.reference(), new Entry(dispatch, revision, response));
    }

    public List<Map<String,Object>> rows() {
        return acknowledged.values().stream().map(Entry::view).toList();
    }
}
