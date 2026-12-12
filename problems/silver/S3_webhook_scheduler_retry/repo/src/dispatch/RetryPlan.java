package dispatch;
final class RetryPlan {
    static boolean retry(int status, int attempts) { return status >= 400 && attempts <= 3; }
    static int delay(int attempts) { return attempts * 5; }
}
