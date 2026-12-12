package dispatch;

final class EndpointConfig {
    static int port() {
        int port = Integer.parseInt(System.getenv("CALLBACK_RECEIVER_PORT"));
        if (port < 1 || port > 65535) throw new IllegalArgumentException("receiver port");
        return port;
    }
}
