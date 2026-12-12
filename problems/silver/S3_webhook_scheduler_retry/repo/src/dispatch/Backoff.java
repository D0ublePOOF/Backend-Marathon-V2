package dispatch;

final class Backoff {
    static long after(long now, int attempt) { return RetryWindow.next(now, attempt); }
}

