package dispatch;
import java.util.*;
import wire.*;
final class DispatchBook {
    private final Map<ReplayKey, ReplayIssue> reissues = new HashMap<>();
    private final DeliveryLineage lineage = new DeliveryLineage();
    private final Map<ReceiptKey, Job> receipts = new LinkedHashMap<>();
    private final Map<Long, Job> index = new HashMap<>();
    private QuietSlip lastQuiet;

    synchronized Reply fileQuiet(QuietSlip slip) {
        lastQuiet = slip;
        return Reply.created(slip.view(true));
    }

    synchronized Reply cancelQuiet(String tenant, String ticket) {
        if (lastQuiet == null || !lastQuiet.ticket().equals(ticket)) return Reply.error(404, "no_slip");
        var cancelled = lastQuiet;
        lastQuiet = null;
        return Reply.ok(cancelled.view(false));
    }

    synchronized Reply plan(long id, Long at) {
        var job = index.get(id);
        if (job == null) return Reply.error(404, "missing");
        long next = at == null ? job.due : Math.max(at, job.due);
        return Reply.ok(Map.of("id", id, "due", job.due, "next", next, "holds", List.of()));
    }

    synchronized Reply receive(Notice n) {
        var key = ReceiptKey.forNotice(n);
        var prior = receipts.get(key);
        if (prior != null) return Reply.ok(prior.view());
        var job = new Job(index.size() + 1L, n);
        index.put(job.id, job);
        receipts.put(key, job);
        return Reply.created(job.view());
    }
    synchronized List<Job> claim(long now) {
        var ready = receipts.values().stream().filter(j -> j.state.equals("waiting") && j.due <= now).toList();
        for (var job : ready) job.state = "sending";
        return ready;
    }
    synchronized void finish(Job job, long now, int status) {
        int number = job.history.size() + 1;
        job.history.add(new Attempt(number, now, status));
        if (status >= 200 && status < 300) job.state = "delivered";
        else if (RetryPlan.retry(status, number)) { job.due = now + RetryPlan.delay(number); job.state = "waiting"; }
        else job.state = "dead";
    }
    synchronized Reply replay(ReplayRequest request) {
        Job source = index.get(request.source());
        if (source == null) return Reply.error(404, "missing");
        ReplayKey key = new ReplayKey("", request.ticket());
        ReplayIssue prior = reissues.get(key);
        if (prior != null && prior.source() == source.id) {
            return Reply.created(index.get(prior.child()).view());
        }
        if (source.state.equals("sending")) return Reply.error(409, "state");
        Notice next = ResendPolicy.nextNotice(source, source.due);
        Job child = JobFactory.create(index.size() + 1L, next);
        if (!source.history.isEmpty()) child.history.add(source.history.getLast());
        receipts.put(ReceiptKey.forNotice(next), child);
        index.put(child.id, child);
        lineage.join(source.id, child.id);
        reissues.put(key, new ReplayIssue(source.id, request.due(), child.id));
        return Reply.created(child.view());
    }

    synchronized Reply lineage(long id) {
        if (!index.containsKey(id)) return Reply.error(404, "missing");
        return Reply.ok(LineageSummary.read(lineage.from(id), index));
    }

    synchronized Reply report(ReportFilter filter) {
        return Reply.ok(DispatchReport.read(receipts.values(), filter));
    }

    synchronized Reply receipt(long id) { Job job = index.get(id); return job == null ? Reply.error(404, "missing") : Reply.ok(job.view()); }
}
