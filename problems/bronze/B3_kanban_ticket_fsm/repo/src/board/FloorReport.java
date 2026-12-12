package board;

import java.util.Collection;
import java.util.List;
import java.util.Map;
import java.util.TreeSet;

final class FloorReport {
    static List<Map<String, Object>> snapshot(Collection<Card> cards, LaneCapacity capacities) {
        var lanes = new TreeSet<>(capacities.lanes());
        for (Card card : cards) if (!card.archived) lanes.add(card.lane);
        var counts = LaneLoad.current(cards);
        return lanes.stream().map(lane -> capacities.view(lane, counts.getOrDefault(lane, 0L)).fields()).toList();
    }
}
