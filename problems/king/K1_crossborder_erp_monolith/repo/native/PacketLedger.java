import java.math.BigInteger;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Base64;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.Map;

final class PacketLedger {
    private static final Map<String, PacketLedger> OPEN = new HashMap<>();
    private static long sequence;
    private final MessageDigest digest;
    private BigInteger total = BigInteger.ZERO;

    private PacketLedger(byte[] envelope) {
        try {
            digest = MessageDigest.getInstance("SHA-256");
        } catch (NoSuchAlgorithmException error) {
            throw new IllegalStateException(error);
        }
        digest.update(envelope);
        digest.update((byte)'\n');
    }

    static String open(String encoded) {
        if (OPEN.size() >= 16) throw new IllegalArgumentException("too many open packets");
        String key = Long.toString(++sequence);
        OPEN.put(key, new PacketLedger(Base64.getDecoder().decode(encoded)));
        return key;
    }

    static String append(String[] entries) {
        PacketLedger packet = OPEN.get(entries[1]);
        if (packet == null) throw new IllegalArgumentException("unknown packet");
        for (int index = 2; index < entries.length; index++) {
            BigInteger value = new BigInteger(entries[index]);
            packet.total = packet.total.add(value);
            packet.digest.update(value.toString().getBytes(StandardCharsets.US_ASCII));
            packet.digest.update((byte)'\n');
        }
        return "";
    }

    static String finish(String key) {
        PacketLedger packet = OPEN.remove(key);
        if (packet == null) throw new IllegalArgumentException("unknown packet");
        return packet.total.toString() + "\t" + HexFormat.of().formatHex(packet.digest.digest());
    }

    static String abort(String key) {
        OPEN.remove(key);
        return "";
    }
}
