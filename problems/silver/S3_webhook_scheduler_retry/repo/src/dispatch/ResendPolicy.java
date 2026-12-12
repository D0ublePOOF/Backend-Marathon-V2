package dispatch;

final class ResendPolicy {
    static boolean eligible(Job job) {
        return job.state.equals("dead");
    }

    static Notice nextNotice(Job source, long due) {
        Notice original = source.notice;
        return new Notice(original.tenant(), original.ref(), original.topic(), due);
    }
}
