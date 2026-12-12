package board;

import java.util.Map;
import wire.Business;

final class Progress {
    static void check(Card card, String next, Map<Long,Card> cards) {
        if (card.state.equals(next)) return;
        boolean allowed = next.equals("active") && card.state.equals("open")
            || next.equals("done") && !card.state.equals("done");
        if (!allowed) throw new Business(409, "transition");
        if (next.equals("done") && card.needs.stream().map(cards::get)
                .anyMatch(c -> !c.archived && c.state.equals("open")))
            throw new Business(409, "waiting");
    }
}
