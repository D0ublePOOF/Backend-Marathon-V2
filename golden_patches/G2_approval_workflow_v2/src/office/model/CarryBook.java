package office.model;

import office.wire.Failure;
import java.util.*;

final class CarryBook {
    private record Filed(CarrySheet command, Map<String,Object> response) {}
    private final Map<String,Filed> receipts = new HashMap<>();

    Map<String,Object> replay(CarrySheet command) {
        var found = receipts.get(command.seal());
        if (found == null) return null;
        if (!found.command.equals(command)) throw new Failure(409, "Seal belongs to a different transfer");
        return found.response;
    }

    Map<String,Object> file(CarrySheet sheet, CarrySource proof, int from, int to, List<String> names, long revision) {
        var response = Map.<String,Object>of("seal", sheet.seal(), "source", sheet.source(),
            "source_round", proof.round(), "source_node", from, "target_node", to,
            "reviewers", List.copyOf(names), "revision", revision);
        receipts.put(sheet.seal(), new Filed(sheet, response));
        return response;
    }
}
