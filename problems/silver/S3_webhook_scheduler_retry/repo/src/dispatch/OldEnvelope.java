package dispatch;
import java.util.Map;
final class OldEnvelope {
    static Notice decode(Map<String,String> f) {
        return new Notice(Fields.need(f,"account"), Fields.need(f,"serial"), Fields.need(f,"kind"),
                          WallClock.seconds(Fields.need(f,"when")));
    }
}
