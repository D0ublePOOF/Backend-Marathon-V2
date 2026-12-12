package dispatch;
final class ClaimPolicy { static boolean ready(Job job, long now) { return job.state.equals("waiting") && job.due <= now; } }
