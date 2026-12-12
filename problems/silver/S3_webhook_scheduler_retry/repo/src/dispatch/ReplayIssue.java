package dispatch;

record ReplayIssue(long source, long due, long child) {
    boolean matches(ReplayRequest request) {
        return source == request.source() && due == request.due();
    }
}
