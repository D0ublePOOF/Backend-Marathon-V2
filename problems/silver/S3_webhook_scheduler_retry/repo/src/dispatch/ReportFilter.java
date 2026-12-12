package dispatch;

import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneOffset;
import java.util.Map;

record ReportFilter(String tenant, long from, long until) {
    static ReportFilter read(Map<String,String> fields) {
        String tenant = Fields.need(fields, "tenant");
        LocalDate day = LocalDate.parse(Fields.need(fields, "day"));
        return new ReportFilter(tenant, day.atStartOfDay().toEpochSecond(ZoneOffset.UTC),
            day.plusDays(1).atStartOfDay().toEpochSecond(ZoneOffset.UTC));
    }
    boolean includes(Attempt attempt) { return attempt.time() >= from && attempt.time() < until; }
    String day() { return Instant.ofEpochSecond(from).atOffset(ZoneOffset.UTC).toLocalDate().toString(); }
}
