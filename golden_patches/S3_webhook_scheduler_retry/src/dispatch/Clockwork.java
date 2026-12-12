package dispatch;

import java.util.ArrayList;
import java.util.concurrent.CompletionException;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;
import wire.Reply;

final class Clockwork {
    private final DispatchBook book;
    private final Callback callback;

    Clockwork(DispatchBook book, Callback callback) {
        this.book = book;
        this.callback = callback;
    }

    Reply tick(long now) {
        var batch = book.claim(now);
        var actions = new ArrayList<CompletableFuture<Void>>(batch.size());
        for (Job job : batch) {
            int number = AttemptNumber.next(job.history);
            actions.add(dispatch(job).thenAccept(status -> book.finish(job, number, now, status)));
        }
        var settled = CompletableFuture.allOf(actions.toArray(CompletableFuture[]::new));
        try {
            settled.join();
        } catch (CompletionException error) {
            // A receiver failure settles inside dispatch. An exception here came from the ledger.
            return Reply.error(500, "receipt_commit_failed");
        }
        return Reply.ok(DispatchSummary.count(batch.size()));
    }

    private CompletableFuture<Integer> dispatch(Job job) {
        try {
            return callback.send(job).orTimeout(2500, TimeUnit.MILLISECONDS)
                .handle((status, error) -> error == null
                    ? CallbackStatus.normalize(status) : NetworkFailure.status(error));
        } catch (RuntimeException error) {
            return CompletableFuture.completedFuture(NetworkFailure.status(error));
        }
    }
}
