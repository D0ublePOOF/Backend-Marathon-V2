package office.model;

import office.wire.Fields;
import java.math.BigDecimal;
import java.util.*;

public record Dispatch(String reference, long revision, List<Signature> decisions) {
    public record Signature(String approver, String decision, String comment) {
        static Signature from(Object raw) {
            var value = Fields.object(raw);
            if (!(value.getOrDefault("comment", "") instanceof String comment)) {
                throw new IllegalArgumentException("Expected signature comment text");
            }
            return new Signature(Fields.text(value, "approver"), Fields.text(value, "decision"), comment);
        }
    }

    public static Dispatch from(Map<String,Object> body) {
        if (!(body.get("decisions") instanceof List<?> decisions) || decisions.isEmpty()) {
            throw new IllegalArgumentException("Expected decisions");
        }
        Object value = body.get("expected_revision");
        if (!(value instanceof BigDecimal number)) throw new IllegalArgumentException("Expected a case revision");
        long revision;
        try { revision = number.longValueExact(); }
        catch (ArithmeticException exc) { throw new IllegalArgumentException("Invalid case revision", exc); }
        return new Dispatch(Fields.text(body, "reference"), revision,
                            decisions.stream().map(Signature::from).toList());
    }
}
