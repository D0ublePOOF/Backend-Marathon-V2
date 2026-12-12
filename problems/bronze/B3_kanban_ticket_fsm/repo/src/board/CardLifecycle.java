package board;

final class CardLifecycle {
    static void archive(Card card) {
        card.archived = true;
    }
}

