package dispatch;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

final class DeliveryLineage {
    private final Map<Long, Long> parent = new HashMap<>();
    private final Map<Long, Long> child = new HashMap<>();

    boolean hasSuccessor(long source) {
        return child.containsKey(source);
    }

    void join(long source, long next) {
        child.put(source, next);
        parent.put(next, source);
    }

    long root(long id) {
        while (parent.containsKey(id)) id = parent.get(id);
        return id;
    }

    List<Long> from(long id) {
        List<Long> jobs = new ArrayList<>();
        for (Long cursor = id; cursor != null; cursor = child.get(cursor)) jobs.add(cursor);
        return jobs;
    }
}
