package office.model;

import java.util.Map;

public record Ballot(int round, int node, String approver, String decision, String comment) {
    public Map<String,Object> view() {
        return Map.of("round_no",round,"node_index",node,"approver",approver,
                      "decision",decision,"comment",comment);
    }
}
