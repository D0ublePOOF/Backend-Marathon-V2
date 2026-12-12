package dispatch;

final class CallbackStatus {
    static int normalize(Integer value) { return value == null ? 503 : value; }
}

