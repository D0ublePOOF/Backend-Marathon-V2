package dispatch;
import java.util.Map;
import java.util.concurrent.*;
import wire.Reply;
final class Clockwork {
    private final DispatchBook book;
    private final Callback callback;
    Clockwork(DispatchBook book, Callback callback) { this.book = book; this.callback = callback; }
    Reply tick(long now) {
        var batch = book.claim(now);
        var actions = batch.stream().map(j -> callback.send(j).thenAccept(status -> book.finish(j, now, status)))
            .toArray(CompletableFuture<?>[]::new);
        CompletableFuture.allOf(actions).orTimeout(3, TimeUnit.SECONDS).join();
        return Reply.ok(Map.of("dispatched", batch.size()));
    }
}
