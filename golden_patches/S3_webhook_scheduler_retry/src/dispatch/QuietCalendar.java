package dispatch;

import java.util.*;
import wire.Reply;

final class QuietCalendar {
    private record Ticket(String tenant, String number) {}
    private final Map<Ticket, QuietSlip> filed = new HashMap<>();
    private final Set<Ticket> cancelled = new HashSet<>();

    Reply file(QuietSlip slip) {
        var key = new Ticket(slip.tenant(), slip.ticket());
        var prior = filed.putIfAbsent(key, slip);
        if (prior == null) return Reply.created(slip.view(true));
        if (!prior.equals(slip)) return Reply.error(409, "ticket");
        return Reply.ok(prior.view(!cancelled.contains(key)));
    }

    Reply cancel(String tenant, String number) {
        var key = new Ticket(tenant, number);
        var slip = filed.get(key);
        if (slip == null) return Reply.error(404, "no_slip");
        cancelled.add(key);
        return Reply.ok(slip.view(false));
    }

    private java.util.stream.Stream<QuietSlip> active(Notice notice) {
        return filed.entrySet().stream().filter(entry -> !cancelled.contains(entry.getKey()))
            .map(Map.Entry::getValue).filter(slip -> slip.covers(notice));
    }

    boolean openAt(Notice notice, long now) {
        return active(notice).noneMatch(slip -> slip.from() <= now && now < slip.until());
    }

    Map<String,Object> plan(Job job, Long asOf) {
        var result = new LinkedHashMap<String,Object>();
        var holds = new ArrayList<String>();
        result.put("id", job.id);
        result.put("due", job.due);
        result.put("holds", holds);
        if (!job.state.equals("waiting")) {
            result.put("next", null);
            return result;
        }
        long start = asOf == null ? job.due : Math.max(job.due, asOf);
        long candidate = start;
        var slips = active(job.notice).sorted(Comparator.comparingLong(QuietSlip::from)
            .thenComparing(QuietSlip::ticket)).toList();
        for (QuietSlip slip : slips) {
            if (slip.until() <= start) continue;
            if (slip.from() > candidate) break;
            holds.add(slip.ticket());
            candidate = Math.max(candidate, slip.until());
        }
        result.put("next", candidate);
        return result;
    }
}
