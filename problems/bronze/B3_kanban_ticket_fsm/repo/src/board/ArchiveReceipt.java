package board;

import java.util.Map;
import wire.Reply;

final class ArchiveReceipt {
    static Reply accepted(Card card) {
        return Reply.ok(Map.of("archived", card.id));
    }
}
