package dispatch;

import java.util.*;

final class Job {
    final long id;
    final Notice notice;
    final List<Attempt> history = new ArrayList<>();
    long due;
    String state = "waiting";
    Job(long id, Notice n) { this.id = id; notice = n; due = n.due(); }
    Map<String,Object> view() {
        return JobView.project(this);
    }
}
