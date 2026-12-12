import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Base64;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.Map;

final class EvidenceLedger {
    private static final Map<String, EvidenceLedger> ACTIVE = new HashMap<>();
    private static long next;
    private final MessageDigest digest;

    private EvidenceLedger(String value) {
        try {
            digest = MessageDigest.getInstance("SHA-256");
        } catch (NoSuchAlgorithmException error) {
            throw new IllegalStateException(error);
        }
        frame(value);
    }

    private void frame(String encoded) {
        byte[] bytes = Base64.getDecoder().decode(encoded);
        if (bytes.length == 0 || bytes.length > 32768) throw new IllegalArgumentException("invalid archive record");
        for (byte value : bytes) {
            if (value == '\r' || value == '\n') throw new IllegalArgumentException("invalid archive framing");
        }
        digest.update(bytes);
        digest.update((byte)'\n');
    }

    static String open(String value) {
        if (ACTIVE.size() >= 16) throw new IllegalArgumentException("too many archive handles");
        String key = Long.toUnsignedString(++next);
        ACTIVE.put(key, new EvidenceLedger(value));
        return key;
    }

    private static EvidenceLedger get(String key) {
        EvidenceLedger cursor = ACTIVE.get(key);
        if (cursor == null) throw new IllegalArgumentException("unknown archive handle");
        return cursor;
    }

    static String append(String[] frames) {
        if (frames.length < 3 || frames.length > 42) throw new IllegalArgumentException("invalid archive batch");
        EvidenceLedger cursor = get(frames[1]);
        for (int index = 2; index < frames.length; index++) cursor.frame(frames[index]);
        return "";
    }

    static String finish(String key) {
        EvidenceLedger cursor = get(key);
        ACTIVE.remove(key);
        return HexFormat.of().formatHex(cursor.digest.digest());
    }

    static String abort(String key) {
        ACTIVE.remove(key);
        return "";
    }
}
