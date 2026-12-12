package board;

final class LaneKey {
    static String of(String lane) {
        return lane == null ? "" : lane.strip();
    }
}

