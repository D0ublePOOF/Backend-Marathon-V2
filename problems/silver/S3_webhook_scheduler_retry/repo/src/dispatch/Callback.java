package dispatch;

import java.util.concurrent.CompletableFuture;

interface Callback {
    CompletableFuture<Integer> send(Job job);
}
