package dispatch;

import java.util.Collection;
import java.util.Map;

final class DispatchReport {
    static Map<String,Object> read(Collection<Job> jobs, ReportFilter filter) {
        ReceiverTotals result = new ReceiverTotals();
        for (Job job : jobs) {
            if (!job.notice.tenant().equals(filter.tenant())) continue;
            for (Attempt attempt : job.history) {
                if (filter.includes(attempt)) result.add(attempt);
            }
        }
        return result.view(filter);
    }
}
