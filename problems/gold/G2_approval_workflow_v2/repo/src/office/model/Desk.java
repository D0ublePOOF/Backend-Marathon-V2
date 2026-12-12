package office.model;

import office.wire.Failure;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicInteger;

public final class Desk {
    private final AtomicInteger counter = new AtomicInteger();
    private final Map<Integer,Docket> active = new ConcurrentHashMap<>();

    public Docket open(Edition edition, String applicant, Map<String,Object> fields, List<String> names) {
        int id = counter.incrementAndGet();
        var docket = new Docket(id, edition, applicant, fields, names);
        active.put(id,docket);
        return docket;
    }

    public Docket get(int id) {
        var docket = active.get(id);
        if (docket == null) throw new Failure(404, "Unknown case");
        return docket;
    }
}
