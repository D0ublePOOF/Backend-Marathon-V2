package board;

import java.util.*;

final class Dependencies {
    static boolean reaches(Map<Long,Card> cards, long from, long target) {
        Card first = cards.get(from);
        return from == target || first.needs.contains(target);
    }
}
