package board;

import java.util.*;

final class MovePlan {
    static List<Card> prepare(List<Long> ids, String state, DeskAccess desk) {
        List<Card> cards = BatchIds.unique(ids).stream().map(desk::get).toList();
        for (Card card : cards) Progress.check(card, state, desk.cards());
        return cards;
    }
    interface DeskAccess {
        Card get(long id);
        Map<Long,Card> cards();
    }
}

