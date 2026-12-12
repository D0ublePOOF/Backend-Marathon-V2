package dispatch;
import java.util.List;
final class AttemptNumber { static int next(List<Attempt> history) { return history.size() + 1; } }
