package office.model;

import office.wire.Fields;
import java.util.*;

public record Stage(String name, String mode, List<String> reviewers) {
    public static Stage from(Object value) {
        var node = Fields.object(value);
        return new Stage(Fields.text(node,"name"),Fields.text(node,"mode"),Fields.strings(node.get("approvers")));
    }

    public Map<String,Object> view() {
        return Map.of("name", name, "mode", mode, "approvers", reviewers);
    }
}
