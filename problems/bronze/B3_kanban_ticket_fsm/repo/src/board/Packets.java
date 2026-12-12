package board;

import java.util.*;
import wire.Business;

final class Packets {
    static List<Long> ids(String csv) {
        if (csv == null || csv.isBlank()) throw new Business(400, "ids_required");
        return Arrays.stream(csv.split(",")).map(String::trim).map(Long::valueOf).toList();
    }
    static long id(Map<String,String> form, String field) {
        if (!form.containsKey(field)) throw new Business(400, "missing_" + field);
        return Long.parseLong(form.get(field));
    }
}
