package dispatch;

final class ClockBoundary {
    static boolean due(long due, long now) { return due <= now; }
}

