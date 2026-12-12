package office.model;

import java.util.Map;

record FilingMaterial(int serial, Edition edition, Map<String,Object> ticket, Map<String,Object> dispatches,
                      Map<String,Object> archive) {
    Map<String,Object> view() {
        return Map.of("serial", serial, "edition", edition.view(), "ticket", ticket,
            "dispatches", dispatches, "archive", archive);
    }
}
