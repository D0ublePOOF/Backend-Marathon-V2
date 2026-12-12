package dispatch;

import java.net.*;
import java.net.http.*;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.regex.Pattern;

public final class Smoke {
    private static final Pattern WAITING = Pattern.compile("\"state\"\\s*:\\s*\"waiting\"");
    private static final Pattern UTC_MIDNIGHT = Pattern.compile("\"due\"\\s*:\\s*1735689600\\s*[,}]");

    public static void main(String[] args) throws Exception {
        var api = wire.Loopback.start(new DispatchRoutes(job -> java.util.concurrent.CompletableFuture.completedFuture(204)));
        try {
            var client = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(2)).build();
            var path = URI.create("http://127.0.0.1:" + api.getAddress().getPort() + "/outbox/notice");
            String[] bookings = {"2025-01-01T05:45:00+05:45", "2024-12-31T20:30:00-03:30"};
            for (int i = 0; i < bookings.length; i++) {
                String stamp = URLEncoder.encode(bookings[i], StandardCharsets.UTF_8);
                String form = "tenant=city&topic=press&ref=A42-" + i + "&at=" + stamp;
                var reply = client.send(HttpRequest.newBuilder(path).timeout(Duration.ofSeconds(3))
                    .POST(HttpRequest.BodyPublishers.ofString(form)).build(), HttpResponse.BodyHandlers.ofString());
                if (reply.statusCode() != 201 || !WAITING.matcher(reply.body()).find()
                        || !UTC_MIDNIGHT.matcher(reply.body()).find()) {
                    throw new AssertionError(bookings[i] + " " + reply.statusCode() + " " + reply.body());
                }
            }
            System.out.println("SHISHAN_TEST_RESULT: passed=1 failed=0 total=1");
        } finally {
            api.stop(0);
        }
    }
}
