package office.model;

import office.wire.Failure;
import java.util.*;

public record CarrySource(Edition edition, int round, OriginalEnvelope envelope,
                          List<Map<String,Object>> originals) {
    int matchingNode(Edition target, int cursor) {
        if (!edition.code().equals(target.code())) throw new Failure(409, "Different template register");
        String caption = target.stages().get(cursor).name();
        long occurrence = target.stages().subList(0, cursor + 1).stream()
            .filter(node -> node.name().equals(caption)).count();
        for (int n = 0; n < edition.stages().size(); n++) {
            if (edition.stages().get(n).name().equals(caption) && --occurrence == 0) return n;
        }
        throw new Failure(409, "Original has no matching desk occurrence");
    }

    List<String> select(int original, Stage target, Set<String> already) {
        Stage source = edition.stages().get(original);
        var approved = new LinkedHashSet<String>();
        for (var row : originals) {
            if (!row.get("node_index").equals(original) || !row.get("decision").equals("approve")) continue;
            approved.add((String)row.get("approver"));
        }
        if (approved.isEmpty() || (source.mode().equals("ALL") && !approved.containsAll(source.reviewers()))) {
            throw new Failure(409, "Source desk lacks completed local signatures");
        }
        var missing = new LinkedHashSet<>(target.reviewers());
        missing.removeAll(already);
        var matches = new ArrayList<String>();
        for (String person : approved) {
            if (!missing.remove(person)) continue;
            matches.add(person);
            if (target.mode().equals("ANY")) break;
        }
        if (matches.isEmpty() || (target.mode().equals("ALL") && !missing.isEmpty())) {
            throw new Failure(409, "Original signers cannot finish the target desk");
        }
        return matches;
    }
}
