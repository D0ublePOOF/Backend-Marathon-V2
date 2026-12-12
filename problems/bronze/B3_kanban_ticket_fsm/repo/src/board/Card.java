package board;

import java.util.*;

final class Card {
    final long id;
    final String lane, title;
    final int number;
    final Set<Long> needs = new LinkedHashSet<>();
    String state = "open";
    boolean archived;
    Card(long id, String lane, int number, String title) {
        this.id = id; this.lane = lane; this.number = number; this.title = title;
    }
    Map<String,Object> view() {
        return Map.of("id", id, "lane", lane, "number", number, "title", title, "state", state, "needs", List.copyOf(needs));
    }
}
