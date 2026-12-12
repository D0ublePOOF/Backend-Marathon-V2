package board;

import java.net.*;
import java.net.http.*;
import java.time.Duration;

public final class Smoke {
    public static void main(String[] args) throws Exception {
        var api = wire.Loopback.start(new BoardRoutes());
        try {
            var client = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(2)).build();
            var path = URI.create("http://127.0.0.1:" + api.getAddress().getPort() + "/board/create");
            var reply = client.send(HttpRequest.newBuilder(path).timeout(Duration.ofSeconds(3))
                .POST(HttpRequest.BodyPublishers.ofString("lane=print&title=Proof")).build(), HttpResponse.BodyHandlers.ofString());
            if (reply.statusCode() != 201 || !reply.body().contains("\"number\":1"))
                throw new AssertionError(reply.statusCode() + " " + reply.body());
            System.out.println("SHISHAN_TEST_RESULT: passed=1 failed=0 total=1");
        } finally {
            api.stop(0);
        }
    }
}
