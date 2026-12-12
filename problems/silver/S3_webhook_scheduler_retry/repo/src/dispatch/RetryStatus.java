package dispatch;

final class RetryStatus {
    static boolean retryable(int status) {
        return status == 408 || status == 429 || status >= 500;
    }
}

