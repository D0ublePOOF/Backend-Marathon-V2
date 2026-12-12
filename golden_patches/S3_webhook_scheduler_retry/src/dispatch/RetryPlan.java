package dispatch;

final class RetryPlan {
    static boolean retry(int status, int attempts) {
        return RetryStatus.retryable(status) && attempts < 3;
    }
    static int delay(int attempts) {
        return attempts == 1 ? 5 : 15;
    }
}
