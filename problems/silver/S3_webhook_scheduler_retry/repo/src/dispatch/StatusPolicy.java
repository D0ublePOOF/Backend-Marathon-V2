package dispatch;

final class StatusPolicy {
    static boolean success(int status) { return status >= 200 && status < 300; }
}

