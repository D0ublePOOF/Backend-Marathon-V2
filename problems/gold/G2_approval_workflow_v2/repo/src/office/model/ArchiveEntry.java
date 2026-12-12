package office.model;

import java.util.LinkedHashMap;
import java.util.Map;

record ArchiveEntry(long revision, String operation, int round, int firstRecord, int recordCount,
                    int firstFile, int fileCount, String reference, String outcome) {
    Map<String,Object> view() {
        Map<String,Object> row = new LinkedHashMap<>();
        row.put("revision", revision);
        row.put("operation", operation);
        row.put("round", round);
        row.put("first_record", firstRecord);
        row.put("record_count", recordCount);
        row.put("first_file", firstFile);
        row.put("file_count", fileCount);
        row.put("reference", reference);
        row.put("outcome", outcome);
        return row;
    }
}
