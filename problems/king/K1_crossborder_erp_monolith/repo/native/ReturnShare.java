import java.math.BigDecimal;
import java.math.RoundingMode;
final class ReturnShare {
    private static BigDecimal prorate(BigDecimal total, BigDecimal count, BigDecimal quantity) {
        return total.multiply(count).divide(quantity, 0, RoundingMode.HALF_EVEN);
    }

    static String portion(String postedMinor, String ordered, String before, String returning) {
        BigDecimal total = new BigDecimal(postedMinor), quantity = new BigDecimal(ordered);
        BigDecimal offset = new BigDecimal(before), count = new BigDecimal(returning);
        return prorate(total, offset.add(count), quantity).subtract(prorate(total, offset, quantity)).toPlainString();
    }
}
