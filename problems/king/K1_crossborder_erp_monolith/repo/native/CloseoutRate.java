import java.math.BigDecimal;
import java.math.BigInteger;
import java.math.RoundingMode;

final class CloseoutRate {
    private static BigInteger amount(String raw) {
        if (!raw.matches("0|[1-9][0-9]{0,30}")) throw new IllegalArgumentException("invalid credit basis");
        return new BigInteger(raw);
    }

    private static BigDecimal rate(String raw) {
        BigDecimal value = new BigDecimal(raw);
        if (value.signum() < 0 || value.scale() > 8 || value.precision() > 25) {
            throw new IllegalArgumentException("invalid clearance rate");
        }
        return value;
    }

    static String evaluate(String value, String exchange) {
        BigInteger basis = amount(value);
        BigDecimal total = new BigDecimal(basis).multiply(rate(exchange));
        BigInteger converted = total.setScale(0, RoundingMode.HALF_EVEN).toBigIntegerExact();
        return converted.subtract(basis).toString();
    }
}
