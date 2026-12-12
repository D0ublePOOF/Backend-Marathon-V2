package dispatch;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

final class Job {
    final long id;
    final Notice notice;
    final List<Attempt> history = new ArrayList<>();
    long due;
    String state = "waiting";

    Job(long id, Notice notice) {
        this.id = id;
        this.notice = notice;
        this.due = CalendarPolicy.due(notice.due());
    }

    Map<String,Object> view() {
        return JobView.project(this);
    }
}
