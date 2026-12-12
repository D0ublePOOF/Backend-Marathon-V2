package dispatch;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import wire.Reply;

final class DispatchBook {
    private final Map<ReplayKey, ReplayIssue> reissues = new HashMap<>();
    private final DeliveryLineage lineage = new DeliveryLineage();
    private final Map<ReceiptKey, Job> receipts = new LinkedHashMap<>();
    private final Map<Long, Job> index = new LinkedHashMap<>();
    private long serial;

    private final QuietCalendar quiet = new QuietCalendar();

    synchronized Reply fileQuiet(QuietSlip slip) { return quiet.file(slip); }

    synchronized Reply cancelQuiet(String tenant, String ticket) { return quiet.cancel(tenant, ticket); }

    synchronized Reply plan(long id, Long at) {
        var job = index.get(id);
        return job == null ? Reply.error(404, "missing") : Reply.ok(quiet.plan(job, at));
    }

    synchronized Reply receive(Notice notice) {
        ReceiptKey key = ReceiptKey.forNotice(notice);
        Job prior = receipts.get(key);
        if (prior != null) {
            return Reply.ok(prior.view());
        }
        Job job = JobFactory.create(++serial, notice);
        register(key, job);
        return Reply.created(job.view());
    }

    private void register(ReceiptKey key, Job job) {
        index.put(job.id, job);
        receipts.put(key, job);
    }

    synchronized List<Job> claim(long now) {
        List<Job> ready = new ArrayList<>();
        for (Job job : index.values()) {
            if (ReplayGuard.terminal(job) || !ClaimPolicy.ready(job, now) || !quiet.openAt(job.notice, now)) continue;
            job.state = "sending";
            ready.add(job);
        }
        return DispatchOrder.stable(ready);
    }

    synchronized void finish(Job job, int number, long now, int status) {
        if (index.get(job.id) != job || !job.state.equals("sending")
                || AttemptNumber.next(job.history) != number) return;
        job.history.add(new Attempt(number, now, status));
        if (RetryPlan.retry(status, number)) {
            job.due = Backoff.after(now, number);
            job.state = "waiting";
        } else {
            job.state = StateTransition.terminal(status);
        }
    }

    synchronized Reply replay(ReplayRequest request) {
        Job source = index.get(request.source());
        if (source == null) return Reply.error(404, "missing");
        ReplayKey key = new ReplayKey(source.notice.tenant(), request.ticket());
        ReplayIssue prior = reissues.get(key);
        if (prior != null) {
            if (!prior.matches(request)) return Reply.error(409, "ticket");
            return Reply.ok(index.get(prior.child()).view());
        }
        if (!ResendPolicy.eligible(source)) return Reply.error(409, "state");
        if (lineage.hasSuccessor(source.id)) return Reply.error(409, "successor");
        Notice next = ResendPolicy.nextNotice(source, request.due());
        Job child = JobFactory.create(++serial, next);
        index.put(child.id, child);
        lineage.join(source.id, child.id);
        reissues.put(key, new ReplayIssue(source.id, request.due(), child.id));
        return Reply.created(child.view());
    }

    synchronized Reply lineage(long id) {
        if (!index.containsKey(id)) return Reply.error(404, "missing");
        return Reply.ok(LineageSummary.read(lineage.from(lineage.root(id)), index));
    }

    synchronized Reply report(ReportFilter filter) {
        return Reply.ok(DispatchReport.read(index.values(), filter));
    }

    synchronized Reply receipt(long id) {
        Job job = index.get(id);
        return job == null ? Reply.error(404, "missing") : Reply.ok(job.view());
    }
}
