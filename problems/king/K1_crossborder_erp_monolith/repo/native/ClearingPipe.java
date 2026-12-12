import java.io.*;
import java.nio.charset.StandardCharsets;
public final class ClearingPipe {
    public static void main(String[] args) throws IOException {
        try (var in = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
             var out = new PrintWriter(new OutputStreamWriter(System.out, StandardCharsets.UTF_8), true)) {
            String line;
            while ((line = in.readLine()) != null) {
                try {
                    String[] cells = line.split("\\t", -1);
                    String result = switch (cells[0]) {
                        case "claim-line" -> CounterPrice.estimate(cells[1], cells[2], cells[3]);
                        case "freight-convert" -> FreightShare.convert(cells[1], cells[2]);
                        case "freight-split" -> FreightShare.split(cells);
                        case "sale" -> SalePrice.convert(cells[1], cells[2], cells[3]);
                        case "dock" -> DockRate.variance(cells[1], cells[2]);
                        case "closeout-score" -> CloseoutRate.evaluate(cells[1], cells[2]);
                        case "closeout-recovery-sum" -> RecoveryAmounts.reverse(cells);
                        case "refund-payout" -> RefundPayout.payout(cells[1], cells[2], cells[3], cells[4]);
                        case "credit" -> ReturnShare.portion(cells[1], cells[2], cells[3], cells[4]);
                        case "packet-open" -> PacketLedger.open(cells[1]);
                        case "packet-append" -> PacketLedger.append(cells);
                        case "packet-finish" -> PacketLedger.finish(cells[1]);
                        case "packet-abort" -> PacketLedger.abort(cells[1]);
                        case "evidence-open" -> EvidenceLedger.open(cells[1]);
                        case "evidence-append" -> EvidenceLedger.append(cells);
                        case "evidence-finish" -> EvidenceLedger.finish(cells[1]);
                        case "evidence-abort" -> EvidenceLedger.abort(cells[1]);
                        default -> throw new IllegalArgumentException();
                    };
                    out.println("OK\t" + result);
                } catch (RuntimeException badFrame) { out.println("ERR\tinvalid"); }
            }
        }
    }
}

final class RefundPayout {
    static String payout(String previousExact, String previousPaid, String localCredit, String rate) {
        java.math.BigDecimal part = new java.math.BigDecimal(localCredit).multiply(new java.math.BigDecimal(rate));
        java.math.BigDecimal exact = new java.math.BigDecimal(previousExact).add(part);
        java.math.BigDecimal paid = exact.setScale(0, java.math.RoundingMode.HALF_EVEN);
        return exact.toPlainString() + "\t" + paid.subtract(new java.math.BigDecimal(previousPaid)).toPlainString()
                + "\t" + paid.toPlainString();
    }
}

final class CounterPrice {
    static String estimate(String total, String pieces, String recalled) {
        java.math.BigDecimal unit = new java.math.BigDecimal(total).divide(new java.math.BigDecimal(pieces),
                0, java.math.RoundingMode.HALF_EVEN);
        return unit.multiply(new java.math.BigDecimal(recalled)).toPlainString();
    }
}
