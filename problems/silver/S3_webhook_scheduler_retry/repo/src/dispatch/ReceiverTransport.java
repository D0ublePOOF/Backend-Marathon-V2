package dispatch;

import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.concurrent.CompletableFuture;

final class ReceiverTransport {
    private final HttpClient client;

    ReceiverTransport(HttpClient.Redirect redirects) {
        client = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(1)).followRedirects(redirects).build();
    }

    CompletableFuture<Integer> send(HttpRequest request) {
        return client.sendAsync(request, HttpResponse.BodyHandlers.discarding())
            .thenApply(HttpResponse::statusCode);
    }
}
