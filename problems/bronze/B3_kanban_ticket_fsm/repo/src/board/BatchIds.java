package board;

import java.util.List;

final class BatchIds {
    static List<Long> unique(List<Long> ids) {
        return ids.stream().distinct().toList();
    }
}

