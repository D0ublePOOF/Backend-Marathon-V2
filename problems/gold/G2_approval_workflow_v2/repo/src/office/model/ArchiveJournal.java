package office.model;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

final class ArchiveJournal {
    private final List<ArchiveEntry> entries = new ArrayList<>();

    void append(ArchiveEntry next) { entries.add(next); }

    List<Map<String,Object>> view() { return entries.stream().map(ArchiveEntry::view).toList(); }
}
