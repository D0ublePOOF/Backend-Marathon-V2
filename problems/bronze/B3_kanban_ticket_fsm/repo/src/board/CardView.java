package board;

import java.util.*;

final class CardView {
    static Map<String,Object> project(Card card) {
        return Map.of("id", card.id, "lane", card.lane, "number", card.number,
            "title", card.title, "state", card.state, "needs", List.copyOf(card.needs));
    }
}

