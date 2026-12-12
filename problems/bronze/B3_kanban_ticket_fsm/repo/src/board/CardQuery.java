package board;

import java.util.Map;
import wire.Business;

final class CardQuery {
    static Card active(Map<Long,Card> cards, long id) {
        Card card = cards.get(id);
        if (card == null || card.archived) throw new Business(404, "missing");
        return card;
    }
}

