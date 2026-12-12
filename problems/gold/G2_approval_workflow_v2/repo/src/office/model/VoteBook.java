package office.model;

import office.wire.Failure;
import java.util.*;

public final class VoteBook {
    private final List<Ballot> log = new ArrayList<>();

    public void record(Ballot next) {
        if (hasDecision(next)) {
            throw new Failure(409, "Decision has already been received");
        }
        log.add(next);
    }

    boolean hasDecision(Ballot next) { return log.stream().anyMatch(prior -> sameReviewer(prior, next)); }

    static boolean sameReviewer(Ballot prior, Ballot next) {
        return prior.round() == next.round() && prior.node() == next.node()
            && prior.approver().equals(next.approver()) && prior.comment().equals(next.comment());
    }

    public long signatures(int round, int node) {
        return log.stream().filter(b -> b.round() == round && b.node() == node && b.decision().equals("approve"))
            .map(Ballot::approver).distinct().count();
    }

    public List<Map<String,Object>> view() { return log.stream().map(Ballot::view).toList(); }
}
