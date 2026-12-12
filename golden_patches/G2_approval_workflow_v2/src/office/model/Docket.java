package office.model;

import office.wire.Failure;
import java.util.*;

public final class Docket {
    private final int id;
    public final Edition edition;
    private final String applicant;
    private Map<String,Object> form;
    private final Enclosures files = new Enclosures();
    private final VoteBook votes = new VoteBook();
    private String status = "pending";
    private int round = 1;
    private int cursor;
    private long revision = 1;
    private final DispatchBook dispatches = new DispatchBook();
    private final ArchiveJournal journal = new ArchiveJournal();
    private final StampArchive stamps = new StampArchive();
    private final CarryBook carryBook = new CarryBook();

    public Docket(int id, Edition edition, String applicant, Map<String,Object> form, List<String> attachments) {
        this.id = id;
        this.edition = edition;
        this.applicant = applicant;
        this.form = form;
        ArchiveWindow initial = ArchiveWindow.before(votes, files);
        files.file(round, attachments);
        stamps.file(round, form, attachments);
        journal.append(initial.commit(revision, "open", round, "", status, votes, files));
    }

    public synchronized Map<String,Object> decide(String approver, String decision, String comment) {
        ArchiveWindow window = ArchiveWindow.before(votes, files);
        var plan = new BallotPlan(edition, votes, round, cursor, status);
        plan.review(approver, decision, comment);
        accept(plan);
        journal.append(window.commit(++revision, "vote", round, "", status, votes, files));
        return view();
    }

    private void accept(BallotPlan plan) {
        plan.record();
        cursor = plan.cursor();
        status = plan.status();
    }

    public synchronized Map<String,Object> reopen(Map<String,Object> next, List<String> attachments) {
        if (!status.equals("rejected")) throw new Failure(409, "Only returned cases can reopen");
        ArchiveWindow window = ArchiveWindow.before(votes, files);
        round++;
        cursor = 0;
        form = next;
        status = "pending";
        files.file(round, attachments);
        stamps.file(round, form, attachments);
        journal.append(window.commit(++revision, "resubmit", round, "", status, votes, files));
        return view();
    }

    public synchronized Map<String,Object> deliver(Map<String,Object> data) {
        var command = Dispatch.from(data);
        var saved = dispatches.replay(command);
        if (saved != null) return saved;
        if (command.revision() != revision) throw new Failure(409, "Dispatch has a stale case revision");
        ArchiveWindow window = ArchiveWindow.before(votes, files);
        var plan = new BallotPlan(edition, votes, round, cursor, status);
        for (var signature : command.decisions()) {
            plan.review(signature.approver(), signature.decision(), signature.comment());
        }
        accept(plan);
        journal.append(window.commit(++revision, "dispatch", round, command.reference(), status, votes, files));
        var response = Map.<String,Object>of("reference", command.reference(), "case", view(), "revision", revision);
        dispatches.save(command, revision, response);
        return response;
    }

    public synchronized CarrySource stampAt(long at) {
        return stamps.at(at, edition, journal.view(), votes.view());
    }

    public synchronized Map<String,Object> carry(CarrySheet sheet, CarrySource source) {
        var receipt = carryBook.replay(sheet);
        if (receipt != null) return receipt;
        if (sheet.source() == id || sheet.revision() != revision || !status.equals("pending")) {
            throw new Failure(409, "Target desk cannot accept this transfer");
        }
        int target = cursor;
        int original = source.matchingNode(edition, target);
        source.envelope().compare(edition, form, files.view(), round);
        var already = new HashSet<String>();
        for (var record : votes.view()) {
            if (record.get("round_no").equals(round) && record.get("node_index").equals(target)
                    && record.get("decision").equals("approve")) already.add((String)record.get("approver"));
        }
        var names = source.select(original, edition.stages().get(target), already);
        var window = ArchiveWindow.before(votes, files);
        var plan = new BallotPlan(edition, votes, round, cursor, status);
        for (String signer : names) plan.review(signer, "approve", sheet.seal());
        accept(plan);
        journal.append(window.commit(++revision, "carry", round, sheet.seal(), status, votes, files));
        return carryBook.file(sheet, source, original, target, names, revision);
    }

    public synchronized Map<String,Object> filingMaterial() {
        Map<String,Object> ticket = view();
        Map<String,Object> relay = dispatchReport();
        Map<String,Object> archive = archiveSnapshot();
        if (!relay.get("revision").equals(archive.get("revision"))) {
            throw new IllegalStateException("Docket archival cut does not match the dispatch book");
        }
        return new FilingMaterial(id, edition, ticket, relay, archive).view();
    }

    public synchronized Map<String,Object> archiveSnapshot() {
        return new ArchiveSnapshot(id, revision, journal.view(), votes.view(), files.view()).view();
    }

    public synchronized Map<String,Object> dispatchReport() {
        return Map.of("serial", id, "revision", revision, "dispatches", dispatches.rows());
    }

    public synchronized Map<String,Object> view() {
        var row = new LinkedHashMap<String,Object>();
        row.put("id",id);
        row.put("template_code",edition.code());
        row.put("template_version",edition.version());
        row.put("applicant",applicant);
        row.put("form_data",form);
        row.put("status",status);
        row.put("current_node_index",cursor);
        row.put("round_no",round);
        row.put("attachments",files.view());
        row.put("records",votes.view());
        return row;
    }
}
