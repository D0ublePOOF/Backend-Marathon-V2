package board;

import java.util.Collection;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import wire.Business;

final class LaneRoster {
    static List<Map<String,Object>> read(Collection<Card> cards, String lane) {
        if (lane == null || lane.isBlank()) throw new Business(400, "lane_required");
        return cards.stream().filter(card -> !card.archived && lane.equals(card.lane))
            .sorted(Comparator.comparingInt(card -> card.number))
            .map(Card::view).toList();
    }
}
