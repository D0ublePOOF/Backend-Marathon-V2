package dispatch;

import java.util.Map;
import wire.Business;

record ReceiptId(long serial) {
    static ReceiptId read(Map<String,String> fields) {
        long id = Long.parseLong(Fields.need(fields, "id"));
        if (id < 1) throw new Business(404, "missing");
        return new ReceiptId(id);
    }
}
