package wire;

public final class Business extends RuntimeException {
    public final int status;
    public Business(int status, String code) { super(code); this.status = status; }
}
