import java.math.BigDecimal;
import java.math.RoundingMode;

final class DockRate {
    private DockRate() {}

    static String variance(String amount, String rate) {
        BigDecimal original = new BigDecimal(amount);
        BigDecimal converted = original.multiply(new BigDecimal(rate));
        return converted.setScale(0, RoundingMode.HALF_EVEN).subtract(original).toPlainString();
    }
}
