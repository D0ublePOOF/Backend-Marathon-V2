package board;

import java.util.Map;

final class CompletionPolicy {
    static boolean ready(Card card, Map<Long,Card> cards) {
        return card.needs.stream().map(cards::get)
            .filter(required -> required != null && !required.archived)
            .allMatch(required -> required.state.equals("done"));
    }
}

