package board;

final class CardFactory {
    static Card open(long id, String lane, int number, String title) {
        return new Card(id, lane, number, title.strip());
    }
}

