package office;

import java.util.Map;
import office.model.Docket;
import office.wire.Reply;
import office.wire.RuleWorker;

final class ArchiveRoutes {
    static Reply dossier(RuleWorker worker, Docket docket) {
        return new Reply(200, worker.ask("dossier", docket.filingMaterial()));
    }

    static Reply timeline(RuleWorker worker, Docket docket) {
        return new Reply(200, worker.ask("timeline", docket.archiveSnapshot()));
    }

    static Reply dispatches(RuleWorker worker, Docket docket) {
        return new Reply(200, worker.ask("dispatch_report", docket.dispatchReport()));
    }

    static Reply ticket(RuleWorker worker, Docket docket, String format) {
        return new Reply(200, worker.ask("report", Map.of("format", format, "ticket", docket.view())));
    }
}
