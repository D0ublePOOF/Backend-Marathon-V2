package office.model;

import office.wire.Failure;
import java.util.*;

public final class Catalog {
    private final Map<String,List<Edition>> history = new HashMap<>();
    private final Map<String,Edition> published = new HashMap<>();

    public synchronized Edition publish(String code, Map<String,Object> definition) {
        var series = history.computeIfAbsent(code, key -> new ArrayList<>());
        var edition = Edition.make(code, series.size() + 1, definition);
        series.add(edition);
        published.put(code, edition);
        return edition;
    }

    public synchronized EditionSpan span(String code, int from, int until) {
        var editions = history.get(code);
        if (editions == null) throw new Failure(404, "Unknown template");
        if (from < 1 || until < from) throw new Failure(400, "Invalid edition range");
        if (until > editions.size()) throw new Failure(404, "Unknown edition");
        return new EditionSpan(editions.get(from - 1), editions.get(until - 1));
    }

    public synchronized Edition latest(String code) {
        Edition result = published.get(code);
        if (result == null) throw new Failure(404, "Unknown template");
        return result;
    }
}
