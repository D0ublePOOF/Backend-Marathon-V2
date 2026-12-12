package office.model;

import office.wire.Failure;
import java.util.*;

final class StampArchive {
    private final Map<Integer,OriginalEnvelope> envelopes = new HashMap<>();

    void file(int round, Map<String,Object> form, List<String> names) {
        envelopes.put(round, new OriginalEnvelope(form, names));
    }

    CarrySource at(long cut, Edition edition, List<Map<String,Object>> journal, List<Map<String,Object>> ballots) {
        if (cut > journal.size()) throw new Failure(409, "Original revision has not been filed");
        int round = ((Number)journal.get((int)cut - 1).get("round")).intValue();
        var originals = new ArrayList<Map<String,Object>>();
        for (var event : journal) {
            long revision = ((Number)event.get("revision")).longValue();
            if (revision > cut) break;
            String operation = (String)event.get("operation");
            if (!event.get("round").equals(round) || !(operation.equals("vote") || operation.equals("dispatch"))) continue;
            int start = ((Number)event.get("first_record")).intValue();
            int count = ((Number)event.get("record_count")).intValue();
            originals.addAll(ballots.subList(start, start + count));
        }
        var envelope = envelopes.get(round);
        return new CarrySource(edition, round, envelope, List.copyOf(originals));
    }
}
