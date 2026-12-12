package office.model;

import office.wire.Fields;
import java.math.BigDecimal;
import java.util.Map;

public record CarrySheet(String seal, int source, long at, long revision) {
    private static long positive(Map<String,Object> body, String name) {
        if (!(body.get(name) instanceof BigDecimal value)) throw new IllegalArgumentException("Missing " + name);
        try {
            long n = value.longValueExact();
            if (n > 0) return n;
        } catch (ArithmeticException ignored) {
            // The printed registry accepts whole revision numbers.
        }
        throw new IllegalArgumentException("Invalid " + name);
    }

    public static CarrySheet read(Map<String,Object> body) {
        long source = positive(body, "source");
        if (source > Integer.MAX_VALUE) throw new IllegalArgumentException("Invalid case serial");
        return new CarrySheet(Fields.text(body, "seal"), (int) source, positive(body, "at"),
                             positive(body, "target_revision"));
    }
}
