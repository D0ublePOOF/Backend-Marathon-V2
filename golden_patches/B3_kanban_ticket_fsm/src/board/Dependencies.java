package board;

import java.util.*;

final class Dependencies {
    static boolean reaches(Map<Long,Card> cards, long from, long target) {
        return GraphWalk.reaches(cards, from, target);
    }
}
