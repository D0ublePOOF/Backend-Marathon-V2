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
    private final DispatchBook dispatches = new DispatchBook();

    public Docket(int id, Edition edition, String applicant, Map<String,Object> form, List<String> attachments) {
        this.id = id;
        this.edition = edition;
        this.applicant = applicant;
        this.form = form;
        files.file(round, attachments);
    }

    public synchronized Map<String,Object> decide(String approver, String decision, String comment) {
        if (!status.equals("pending")) throw new Failure(409, "Case closed");
        Stage stage = edition.stages().get(cursor);
        if (!stage.reviewers().contains(approver)) throw new Failure(403, "Reviewer is not assigned here");
        if (!Set.of("approve","reject").contains(decision)) throw new Failure(400,"Unknown decision");
        votes.record(new Ballot(round,cursor,approver,decision,comment));
        if (decision.equals("reject")) {
            status = "rejected";
        } else if (stage.mode().equals("ANY") || votes.signatures(round,cursor) == stage.reviewers().size()) {
            if (cursor + 1 == edition.stages().size()) status = "approved";
            else cursor++;
        }
        return view();
    }

    public synchronized Map<String,Object> reopen(Map<String,Object> next, List<String> attachments) {
        if (!status.equals("rejected")) throw new Failure(409, "Only returned cases can reopen");
        round++;
        form = next;
        status = "pending";
        files.file(round, attachments);
        return view();
    }

    public synchronized Map<String,Object> deliver(Map<String,Object> data) {
        var dispatch = Dispatch.from(data);
        var saved = dispatches.replay(dispatch);
        if (saved != null) return Map.of("reference", dispatch.reference(), "case", view());
        for (var decision : dispatch.decisions()) {
            try {
                decide(decision.approver(), decision.decision(), decision.comment());
            } catch (Failure exc) {
                if (exc.status != 409) throw exc;
            }
        }
        var response = Map.<String,Object>of("reference", dispatch.reference(), "case", view());
        dispatches.save(dispatch, dispatches.rows().size() + 2L, response);
        return response;
    }

    public synchronized CarrySource stampAt(long at) {
        var attachments = files.view().stream().filter(row -> row.get("round_no").equals(round))
            .map(row -> (String) row.get("filename")).toList();
        var original = new OriginalEnvelope(form, attachments);
        return new CarrySource(edition, round, original, votes.view());
    }

    public synchronized Map<String,Object> carry(CarrySheet sheet, CarrySource source) {
        int target = cursor;
        int original = source.matchingNode(edition, target);
        source.envelope().compare(edition, form, files.view(), round);
        var credited = new ArrayList<String>();
        for (var record : source.originals()) {
            if (!record.get("node_index").equals(original) || !record.get("decision").equals("approve")) continue;
            String who = (String)record.get("approver");
            decide(who, "approve", sheet.seal());
            credited.add(who);
            break;
        }
        if (credited.isEmpty()) throw new Failure(409, "Original desk has no approval");
        return Map.of("seal", sheet.seal(), "source", sheet.source(), "source_round", source.round(),
                      "source_node", original, "target_node", target, "reviewers", credited,
                      "revision", votes.view().size() + 1);
    }

    public synchronized Map<String,Object> filingMaterial() {
        return new FilingMaterial(id, edition, view(), dispatchReport(), archiveSnapshot()).view();
    }

    public synchronized Map<String,Object> archiveSnapshot() {
        var journal = new ArchiveJournal();
        var signatures = votes.view();
        var attachments = files.view();
        journal.append(new ArchiveEntry(1, "open", 1, 0, 0, 0, attachments.size(), "", "pending"));
        for (int index = 0; index < signatures.size(); index++) {
            Map<String,Object> signature = signatures.get(index);
            journal.append(new ArchiveEntry(index + 2L, "vote", (int) signature.get("round_no"),
                index, 1, attachments.size(), 0, "", (String) signature.get("decision")));
        }
        return new ArchiveSnapshot(id, signatures.size() + 1L, journal.view(), signatures, attachments).view();
    }

    public synchronized Map<String,Object> dispatchReport() {
        return Map.of("serial", id, "revision", dispatches.rows().size() + 1, "dispatches", dispatches.rows());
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
