package board;

import java.util.*;

final class NumberBook {
    static int next(Collection<Card> cards, String lane) {
        Set<Integer> printed = new HashSet<>();
        for (Card card : cards) if (card.lane.equals(lane)) printed.add(card.number);
        int number = 1;
        while (printed.contains(number)) number++;
        return number;
    }
}
