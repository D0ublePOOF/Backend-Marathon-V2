package office.model;

import java.util.Map;

public record EditionSpan(Edition before, Edition after) {
    public Map<String,Object> view() {
        return Map.of("before", before.view(), "after", after.view());
    }
}
