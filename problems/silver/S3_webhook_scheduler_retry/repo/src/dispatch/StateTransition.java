package dispatch;

final class StateTransition {
    static String terminal(int status) { return StatusPolicy.success(status) ? "delivered" : "dead"; }
}

