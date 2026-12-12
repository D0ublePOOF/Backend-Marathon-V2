package office.wire;

public final class Failure extends RuntimeException {
    public final int status;
    public Failure(int status, String message) { super(message); this.status = status; }
}
