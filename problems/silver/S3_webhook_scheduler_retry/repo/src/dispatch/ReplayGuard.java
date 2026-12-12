package dispatch;

final class ReplayGuard {
    static boolean terminal(Job job) { return ReceiptState.terminal(job.state); }
}

