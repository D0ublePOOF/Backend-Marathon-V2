package dispatch;

final class EndpointHealth {
    static boolean retryable(int status) { return RetryStatus.retryable(status); }
}

