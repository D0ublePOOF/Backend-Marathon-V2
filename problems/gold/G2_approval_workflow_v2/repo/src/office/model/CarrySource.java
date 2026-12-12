package office.model;

import office.wire.Failure;
import java.util.List;
import java.util.Map;

public record CarrySource(Edition edition, int round, OriginalEnvelope envelope,
                          List<Map<String,Object>> originals) {
    int matchingNode(Edition target, int cursor) {
        String name = target.stages().get(cursor).name();
        for (int i = 0; i < edition.stages().size(); i++) {
            if (edition.stages().get(i).name().equals(name)) return i;
        }
        throw new Failure(409, "No matching review desk");
    }
}
