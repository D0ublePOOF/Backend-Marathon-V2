package dispatch;

final class RetryWindow {
    static long next(long now, int attempt) { return now + (attempt == 1 ? 5 : 15); }
}

