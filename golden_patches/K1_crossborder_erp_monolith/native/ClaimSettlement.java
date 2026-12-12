import java.math.BigInteger;
import java.util.Arrays;
import java.util.StringJoiner;

final class ClaimSettlement {
    private record Cover(BigInteger face, int[] lines) {}

    private record Witness(int[] marked, BigInteger[] gross, BigInteger[] net, BigInteger total) {
        boolean preferredTo(Witness other, boolean maximize) {
            if (other == null) return true;
            int order = total.compareTo(other.total);
            if (order == 0) return Arrays.compare(marked, other.marked) < 0;
            return maximize ? order > 0 : order < 0;
        }

        void appendRows(StringJoiner result) {
            for (int i = 0; i < marked.length; i++) {
                BigInteger covered = gross[i].subtract(net[i]);
                result.add(marked[i] + "," + gross[i] + "," + covered + "," + net[i]);
            }
        }
    }

    private static int[] numbers(String[] parts, int start) {
        int[] values = new int[parts.length - start];
        for (int i = start; i < parts.length; i++) values[i - start] = Integer.parseInt(parts[i]);
        return values;
    }

    private static BigInteger prefix(BigInteger price, BigInteger quantity, BigInteger end) {
        BigInteger[] qr = price.multiply(end).divideAndRemainder(quantity);
        int half = qr[1].shiftLeft(1).compareTo(quantity);
        if (half > 0 || (half == 0 && qr[0].testBit(0))) return qr[0].add(BigInteger.ONE);
        return qr[0];
    }

    private static BigInteger[] purchase(String field) {
        String[] parts = field.split(",");
        BigInteger price = new BigInteger(parts[0]);
        BigInteger quantity = new BigInteger(parts[1]);
        BigInteger offset = new BigInteger(parts[2]);
        BigInteger first = prefix(price, quantity, offset);
        BigInteger[] gross = new BigInteger[Integer.parseInt(parts[3]) + 1];
        gross[0] = BigInteger.ZERO;
        for (int count = 1; count < gross.length; count++) {
            BigInteger end = offset.add(BigInteger.valueOf(count));
            gross[count] = prefix(price, quantity, end).subtract(first);
        }
        return gross;
    }

    private static Witness assess(BigInteger[][] purchases, Cover[] covers, int[] marked) {
        BigInteger[] gross = new BigInteger[marked.length];
        for (int i = 0; i < marked.length; i++) gross[i] = purchases[i][marked[i]];
        BigInteger[] net = gross.clone();
        for (Cover cover : covers) {
            BigInteger remaining = cover.face;
            for (int line : cover.lines) {
                if (remaining.signum() == 0) break;
                BigInteger applied = net[line].min(remaining);
                net[line] = net[line].subtract(applied);
                remaining = remaining.subtract(applied);
            }
        }
        BigInteger total = BigInteger.ZERO;
        for (BigInteger amount : net) total = total.add(amount);
        return new Witness(marked, gross, net, total);
    }

    static String quote(String[] fields) {
        int lineCount = Integer.parseInt(fields[1]);
        int coverCount = Integer.parseInt(fields[2]);
        int cursor = 3;
        BigInteger[][] purchases = new BigInteger[lineCount][];
        for (int i = 0; i < lineCount; i++) purchases[i] = purchase(fields[cursor++]);
        Cover[] covers = new Cover[coverCount];
        for (int i = 0; i < coverCount; i++) {
            String[] parts = fields[cursor++].split(",");
            covers[i] = new Cover(new BigInteger(parts[0]), numbers(parts, 1));
        }
        Witness low = null;
        Witness high = null;
        while (cursor < fields.length) {
            int[] marked = numbers(fields[cursor++].split(","), 0);
            Witness candidate = assess(purchases, covers, marked);
            if (candidate.preferredTo(low, false)) low = candidate;
            if (candidate.preferredTo(high, true)) high = candidate;
        }

        if (low == null) throw new IllegalArgumentException("missing reserve schedule");
        StringJoiner result = new StringJoiner("\t");
        result.add(low.total.toString()).add(high.total.toString());
        low.appendRows(result);
        high.appendRows(result);
        return result.toString();
    }
}
