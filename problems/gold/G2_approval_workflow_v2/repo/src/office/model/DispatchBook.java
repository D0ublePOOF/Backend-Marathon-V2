package office.model;

import java.util.*;

public final class DispatchBook {
    private final Map<String,Map<String,Object>> acknowledged = new LinkedHashMap<>();

    public Map<String,Object> find(String reference) { return acknowledged.get(reference); }

    public Map<String,Object> replay(Dispatch dispatch) { return find(dispatch.reference()); }

    public void save(Dispatch dispatch, Map<String,Object> response) {
        acknowledged.put(dispatch.reference(), response);
    }

    public void save(Dispatch dispatch, long revision, Map<String,Object> response) { save(dispatch, response); }

    public int size() { return acknowledged.size(); }

    public List<Map<String,Object>> rows() {
        return acknowledged.keySet().stream().map(key -> Map.<String,Object>of(
            "reference", key, "revision", 0, "decision_count", 0)).toList();
    }
}
