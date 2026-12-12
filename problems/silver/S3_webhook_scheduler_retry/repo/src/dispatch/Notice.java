package dispatch;
import java.util.Map;
record Notice(String tenant, String ref, String topic, long due) {
    static Notice read(Map<String,String> fields) {
        return new Notice(Fields.need(fields, "tenant"), Fields.need(fields, "ref"),
                Fields.need(fields, "topic"), WallClock.seconds(Fields.need(fields, "at")));
    }
}
