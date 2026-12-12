package dispatch;

import java.net.URI;
import java.net.http.HttpRequest;
import java.time.Duration;

final class ReceiverRequest {
    static HttpRequest post(URI endpoint, Job job) {
        return HttpRequest.newBuilder(endpoint).timeout(Duration.ofSeconds(2))
            .header("Content-Type", "application/json")
            .POST(HttpRequest.BodyPublishers.ofString(DeliveryPacket.encode(job))).build();
    }
}
