package board;

import java.util.Map;

record MobileCommand(long ticket, String column) {
    static MobileCommand read(Map<String,String> fields) {
        return new MobileCommand(Packets.id(fields, "ticket"), fields.getOrDefault("column", ""));
    }
    String state() { return OldDesk.state(column); }
}
