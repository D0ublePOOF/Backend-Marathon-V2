package dispatch;

public final class Server {
    public static void main(String[] args) throws Exception {
        var server = wire.Loopback.start(new DispatchRoutes(new HttpCallback(EndpointConfig.port())));
        System.out.println("PORT " + server.getAddress().getPort());
        new java.util.concurrent.CountDownLatch(1).await();
    }
}
