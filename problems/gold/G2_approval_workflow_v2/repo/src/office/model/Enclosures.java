package office.model;

import java.util.*;

public final class Enclosures {
    private final List<Map<String,Object>> entries = new ArrayList<>();
    public void file(int round, List<String> names) {
        for (var name : names) entries.add(Map.of("round_no",round,"filename",name));
    }
    public List<Map<String,Object>> view() { return List.copyOf(entries); }
}
