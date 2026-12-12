from . import approve, intake, rebuild, report, view

MUTATIONS = {"sampleStage", "sampleApprove", "sampleRebuild"}


def inspect(db, native, tenant, head, body):
    return view.inspect(db, tenant, body["sample"])


def list_samples(db, native, tenant, head, body):
    return report.report(db, tenant, body)


HANDLERS = {"sampleStage": intake.stage, "sampleApprove": approve.approve, "sampleRebuild": rebuild.rebuild,
            "sampleView": inspect, "sampleReport": list_samples}
