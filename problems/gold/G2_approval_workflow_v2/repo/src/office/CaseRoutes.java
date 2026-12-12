package office;

import office.model.*;
import office.wire.*;
import java.util.*;

public final class CaseRoutes {
    private final RuleWorker rules;
    private final Catalog templates = new Catalog();
    private final Desk cases = new Desk();

    public CaseRoutes(RuleWorker rules) { this.rules = rules; }

    public Reply dispatch(String verb, String path, Map<String,Object> body) {
        String[] segment = path.split("/");
        if (verb.equals("POST") && segment.length == 6 && segment[1].equals("desk")
                && segment[2].equals("v1") && segment[3].equals("cases") && segment[5].equals("dispatch")) {
            var docket = cases.get(Integer.parseInt(segment[4]));
            return new Reply(200, docket.deliver(Fields.object(rules.ask("desk_dispatch", body))));
        }
        if (verb.equals("GET") && segment.length == 7 && segment[1].equals("api")
                && segment[2].equals("templates") && segment[4].equals("compare")) {
            var range = VersionRequest.read(segment);
            return new Reply(200, rules.ask("edition_diff", templates.span(range.code(), range.before(), range.after()).view()));
        }
        if (verb.equals("POST") && segment.length == 5 && segment[1].equals("api")
                && segment[2].equals("templates") && segment[4].equals("versions")) {
            var prepared = Fields.object(rules.ask("publish",body));
            return new Reply(201,templates.publish(segment[3],prepared).view());
        }
        if (verb.equals("POST") && path.equals("/api/instances")) {
            Edition edition = templates.latest(Fields.text(body,"template_code"));
            var fields = validate(edition,body);
            var names = Fields.strings(body.getOrDefault("attachments",List.of()));
            var docket = cases.open(edition, String.valueOf(body.getOrDefault("applicant","emp")), fields, names);
            return new Reply(201,docket.view());
        }
        if (verb.equals("GET") && segment.length == 4 && segment[1].equals("catalog") && segment[2].equals("cards")) {
            return new Reply(200,rules.ask("card",Map.of("name",segment[3])));
        }
        if (segment.length >= 4 && segment[1].equals("api") && segment[2].equals("instances")) {
            var docket = cases.get(Integer.parseInt(segment[3]));
            if (verb.equals("GET") && segment.length == 4) return new Reply(200,docket.view());
            if (verb.equals("POST") && segment.length == 5 && segment[4].equals("carryovers")) {
                var sheet = CarrySheet.read(body);
                var source = cases.get(sheet.source()).stampAt(sheet.at());
                return new Reply(200, docket.carry(sheet, source));
            }
            if (verb.equals("POST") && segment.length == 5 && segment[4].equals("excerpt")) {
                return new Reply(200, rules.ask("excerpt", Map.of("request", body, "filing", docket.filingMaterial())));
            }
            if (verb.equals("GET") && segment.length == 6 && segment[4].equals("reports")) {
                return switch (segment[5]) {
                    case "dossier" -> ArchiveRoutes.dossier(rules, docket);
                    case "timeline" -> ArchiveRoutes.timeline(rules, docket);
                    case "dispatch" -> ArchiveRoutes.dispatches(rules, docket);
                    default -> ArchiveRoutes.ticket(rules, docket, segment[5]);
                };
            }
            if (verb.equals("POST") && segment.length == 5 && segment[4].equals("dispatch")) {
                return new Reply(200, docket.deliver(Fields.object(rules.ask("dispatch", body))));
            }
            if (verb.equals("POST") && segment.length == 5 && segment[4].equals("decide")) {
                return new Reply(200,docket.decide(Fields.text(body,"approver"), Fields.text(body,"decision"),
                                  String.valueOf(body.getOrDefault("comment",""))));
            }
            if (verb.equals("POST") && segment.length == 5 && segment[4].equals("resubmit")) {
                var form = validate(docket.edition,body);
                var names = Fields.strings(body.getOrDefault("attachments",List.of()));
                return new Reply(200,docket.reopen(form,names));
            }
        }
        throw new Failure(404,"Unknown operation");
    }

    private Map<String,Object> validate(Edition edition, Map<String,Object> body) {
        var form = Fields.object(body.getOrDefault("form_data",Map.of()));
        return Fields.object(rules.ask("form",Map.of("required_fields",edition.required(),"form_data",form)));
    }
}
