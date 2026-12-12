package board;

import java.util.*;

final class GraphWalk {
    static boolean reaches(Map<Long,Card> cards, long from, long target) {
        Deque<Long> pending = new ArrayDeque<>();
        Set<Long> visited = new HashSet<>();
        pending.push(from);
        while (!pending.isEmpty()) {
            long current = pending.pop();
            if (current == target) return true;
            if (!visited.add(current)) continue;
            Card card = cards.get(current);
            if (card != null) for (long need : card.needs) pending.push(need);
        }
        return false;
    }
}

