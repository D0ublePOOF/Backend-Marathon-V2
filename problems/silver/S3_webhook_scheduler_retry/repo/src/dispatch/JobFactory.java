package dispatch;

final class JobFactory {
    static Job create(long id, Notice notice) { return new Job(id, notice); }
}

