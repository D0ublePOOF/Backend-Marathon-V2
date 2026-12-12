import java.math.BigInteger;

final class RecoveryAmounts {
    static String reverse(String[] row) {
        if (row.length < 2 || row.length > 101) throw new IllegalArgumentException("invalid correction batch");
        BigInteger sum = BigInteger.ZERO;
        for (int i = 1; i < row.length; i++) {
            String amount = row[i];
            if (!amount.matches("0|-?[1-9][0-9]{0,45}")) throw new IllegalArgumentException("non-canonical correction amount");
            sum = sum.subtract(new BigInteger(amount));
        }
        return sum.toString();
    }
}
