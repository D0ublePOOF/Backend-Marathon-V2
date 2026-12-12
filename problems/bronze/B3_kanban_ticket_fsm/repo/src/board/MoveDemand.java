package board;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

final class MoveDemand {
    static Map<String, Long> additional(List<Card> batch, String state) {
        Map<String, Long> counts = new HashMap<>();
        if (state.equals("active")) {
            for (Card card : batch) {
                if (!card.state.equals("active")) counts.merge(card.lane, 1L, Long::sum);
            }
        }
        return counts;
    }
}
