package board;

final class TransitionPolicy {
    static boolean allowed(String current, String next) {
        return current.equals(next)
            || current.equals("open") && next.equals("active")
            || current.equals("active") && next.equals("done");
    }
}

