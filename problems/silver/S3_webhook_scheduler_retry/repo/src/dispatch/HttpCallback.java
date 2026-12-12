package dispatch;

import java.net.URI;
import java.util.concurrent.CompletableFuture;
import java.net.http.HttpClient;

final class HttpCallback implements Callback {
    private final URI endpoint;
    private final ReceiverTransport transport = new ReceiverTransport(HttpClient.Redirect.NORMAL);
    HttpCallback(int port) { endpoint = URI.create("http://127.0.0.1:" + port + "/receive"); }
    public CompletableFuture<Integer> send(Job job) {
        return transport.send(ReceiverRequest.post(endpoint, job))
            .thenApply(CallbackStatus::normalize)
            .exceptionally(NetworkFailure::status);
    }
}
