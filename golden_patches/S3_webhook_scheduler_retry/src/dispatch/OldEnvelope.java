package dispatch;

import java.util.Map;

final class OldEnvelope {
    static Notice decode(Map<String,String> f) {
        return LegacyNotice.decode(new Notice(TenantKey.normalize(Fields.need(f,"account")),
                EventKey.normalize(Fields.need(f,"serial")), EventKey.normalize(Fields.need(f,"kind")),
                WallClock.seconds(Fields.need(f,"when"))));
    }
}
