import java.math.BigDecimal;
import java.math.BigInteger;
import java.math.RoundingMode;
import java.util.Arrays;
import java.util.Comparator;
import java.util.stream.Collectors;

final class FreightShare {
    static String convert(String amount, String rate) {
        return new BigDecimal(amount).multiply(new BigDecimal(rate))
            .setScale(0, RoundingMode.HALF_EVEN).toPlainString();
    }

    static String split(String[] fields) {
        BigInteger total = new BigInteger(fields[1]);
        BigInteger[] weights = Arrays.stream(fields, 2, fields.length)
            .map(BigInteger::new).toArray(BigInteger[]::new);
        BigInteger denominator = Arrays.stream(weights).reduce(BigInteger.ZERO, BigInteger::add);
        BigInteger[] amounts = new BigInteger[weights.length];
        BigInteger[] residues = new BigInteger[weights.length];
        Integer[] order = new Integer[weights.length];
        BigInteger leftover = total.abs();
        for (int i = 0; i < weights.length; ++i) {
            BigInteger[] qr = total.abs().multiply(weights[i]).divideAndRemainder(denominator);
            amounts[i] = qr[0];
            residues[i] = qr[1];
            order[i] = i;
            leftover = leftover.subtract(qr[0]);
        }
        Arrays.sort(order, Comparator.<Integer, BigInteger>comparing(i -> residues[i]).reversed()
            .thenComparingInt(i -> i));
        for (int i = 0; i < leftover.intValueExact(); ++i) {
            int index = order[i];
            amounts[index] = amounts[index].add(BigInteger.ONE);
        }
        return Arrays.stream(amounts).map(x -> total.signum() < 0 ? x.negate() : x)
            .map(BigInteger::toString).collect(Collectors.joining("\t"));
    }
}
