package office.model;

import office.wire.Failure;
import java.util.*;

final class BallotPlan {
    private final Edition edition;
    private final VoteBook history;
    private final int round;
    private final List<Ballot> additions = new ArrayList<>();
    private int cursor;
    private String status;

    BallotPlan(Edition edition, VoteBook history, int round, int cursor, String status) {
        this.edition = edition;
        this.history = history;
        this.round = round;
        this.cursor = cursor;
        this.status = status;
    }

    void review(String signer, String outcome, String comment) {
        if (!status.equals("pending")) throw new Failure(409, "Case closed");
        Stage stage = edition.stages().get(cursor);
        if (!stage.reviewers().contains(signer)) throw new Failure(403, "Reviewer is not assigned here");
        if (!Set.of("approve", "reject").contains(outcome)) throw new Failure(400, "Unknown decision");
        var next = new Ballot(round, cursor, signer, outcome, comment);
        if (history.hasDecision(next) || additions.stream().anyMatch(prior -> VoteBook.sameReviewer(prior, next))) {
            throw new Failure(409, "Decision has already been received");
        }
        additions.add(next);
        if (outcome.equals("reject")) {
            status = "rejected";
        } else if (stage.mode().equals("ANY") || signatures() == stage.reviewers().size()) {
            if (cursor + 1 == edition.stages().size()) status = "approved";
            else cursor++;
        }
    }

    private long signatures() {
        return history.signatures(round, cursor) + additions.stream()
            .filter(ballot -> ballot.node() == cursor && ballot.decision().equals("approve"))
            .map(Ballot::approver).distinct().count();
    }

    void record() { additions.forEach(history::record); }

    int cursor() { return cursor; }

    String status() { return status; }
}
