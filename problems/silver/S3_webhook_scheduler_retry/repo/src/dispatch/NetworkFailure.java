package dispatch;

final class NetworkFailure {
    static int status(Throwable error) { return 503; }
}

