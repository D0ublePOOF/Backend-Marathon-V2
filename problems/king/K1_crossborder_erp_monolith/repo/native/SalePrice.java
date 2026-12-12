import java.math.BigDecimal;
import java.math.RoundingMode;
final class SalePrice {
    static String convert(String sourceMinor, String quantity, String rate) {
        BigDecimal unit = new BigDecimal(sourceMinor).multiply(new BigDecimal(rate));
        BigDecimal count = new BigDecimal(quantity);
        return unit.multiply(count).setScale(0, RoundingMode.HALF_EVEN).toPlainString();
    }
}
