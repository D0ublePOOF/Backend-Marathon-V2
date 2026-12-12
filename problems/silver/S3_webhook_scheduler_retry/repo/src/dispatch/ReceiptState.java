package dispatch;

final class ReceiptState {
    static boolean terminal(String state) { return state.equals("delivered") || state.equals("dead"); }
}

