package board;

import java.util.BitSet;
import java.util.Collection;

final class NumberBook {
    static int next(Collection<Card> cards, String lane) {
        // For n rows there is always a vacant position in 1..n+1.
        int bound = cards.size() + 1;
        BitSet occupied = new BitSet(bound);
        for (Card card : cards) {
            if (card.archived || !card.lane.equals(lane)) continue;
            if (card.number >= 1 && card.number <= bound) {
                occupied.set(card.number - 1);
            }
        }
        return occupied.nextClearBit(0) + 1;
    }
}
