package dispatch;

import java.net.URI;
import java.net.http.HttpClient;
import java.util.concurrent.CompletableFuture;

final class HttpCallback implements Callback {
    private final URI endpoint;
    private final ReceiverTransport transport;

    HttpCallback(int port) {
        endpoint = URI.create("http://127.0.0.1:" + port + "/receive");
        transport = new ReceiverTransport(HttpClient.Redirect.NEVER);
    }

    public CompletableFuture<Integer> send(Job job) {
        var request = ReceiverRequest.post(endpoint, job);
        return transport.send(request).exceptionally(NetworkFailure::status);
    }
}
