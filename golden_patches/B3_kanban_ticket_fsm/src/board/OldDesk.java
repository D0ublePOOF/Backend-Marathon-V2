package board;

final class OldDesk {
    static String state(String input) {
        return LegacyColumnPolicy.translate(input);
    }
}
