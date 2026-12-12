package board;

import java.util.Collection;
import java.util.HashMap;
import java.util.Map;

final class LaneLoad {
    static Map<String, Long> current(Collection<Card> cards) {
        Map<String, Long> active = new HashMap<>();
        for (Card card : cards) {
            if (!card.archived && card.state.equals("active")) active.merge(card.lane, 1L, Long::sum);
        }
        return active;
    }
}
