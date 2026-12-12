package office.model;

import office.wire.Fields;
import java.util.*;

public record Edition(String code, int version, List<String> required, List<Stage> stages) {
    public static Edition make(String code, int version, Map<String,Object> value) {
        var stages = ((List<?>) value.get("nodes")).stream().map(Stage::from).toList();
        return new Edition(code, version, Fields.strings(value.get("required_fields")), stages);
    }

    public Map<String,Object> view() {
        return Map.of("code",code,"version",version,"required_fields",required,
                      "nodes",stages.stream().map(Stage::view).toList());
    }
}
