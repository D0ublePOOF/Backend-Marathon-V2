package board;

import java.util.Map;
import wire.Business;

final class Progress {
    static void check(Card card, String next, Map<Long,Card> cards) {
        if (card.state.equals(next)) return;
        if (!TransitionPolicy.allowed(card.state, next)) throw new Business(409, "transition");
        if (next.equals("done") && !CompletionPolicy.ready(card, cards))
            throw new Business(409, "waiting");
    }
}
