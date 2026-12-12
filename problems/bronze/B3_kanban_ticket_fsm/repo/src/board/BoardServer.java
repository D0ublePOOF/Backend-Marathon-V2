package board;

public final class BoardServer {
    public static void main(String[] args) throws Exception {
        var server = wire.Loopback.start(new BoardRoutes());
        System.out.println("PORT " + server.getAddress().getPort());
        new java.util.concurrent.CountDownLatch(1).await();
    }
}
