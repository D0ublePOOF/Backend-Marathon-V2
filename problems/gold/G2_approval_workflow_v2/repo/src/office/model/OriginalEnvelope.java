package office.model;

import office.wire.Failure;
import java.util.*;

record OriginalEnvelope(Map<String,Object> form, List<String> files) {
    OriginalEnvelope {
        form = Collections.unmodifiableMap(new LinkedHashMap<>(form));
        files = List.copyOf(files);
    }

    private static boolean sameValue(Object left, Object right) {
        if (left instanceof java.math.BigDecimal a && right instanceof java.math.BigDecimal b) return a.compareTo(b) == 0;
        if (left instanceof List<?> a && right instanceof List<?> b) {
            if (a.size() != b.size()) return false;
            for (int n = 0; n < a.size(); n++) if (!sameValue(a.get(n), b.get(n))) return false;
            return true;
        }
        if (left instanceof Map<?,?> a && right instanceof Map<?,?> b) {
            if (!a.keySet().equals(b.keySet())) return false;
            for (Object field : a.keySet()) if (!sameValue(a.get(field), b.get(field))) return false;
            return true;
        }
        return Objects.equals(left, right);
    }

    void compare(Edition target, Map<String,Object> request, List<Map<String,Object>> targetFiles, int targetRound) {
        for (String field : target.required()) {
            if (!form.containsKey(field) || !sameValue(form.get(field), request.get(field))) {
                throw new Failure(409, "Different material in a required field");
            }
        }
        var copies = new HashMap<String,Integer>();
        for (var name : files) copies.merge(name, 1, Integer::sum);
        for (var file : targetFiles) {
            if (!file.get("round_no").equals(targetRound)) continue;
            String name = (String)file.get("filename");
            if (copies.merge(name, -1, Integer::sum) < 0) throw new Failure(409, "Original enclosure missing");
        }
    }
}
