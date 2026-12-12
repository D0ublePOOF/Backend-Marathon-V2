from . import history, lifecycle, records


def read(db, engine, tenant, head, body):
    ticket = body["request"]
    return records.view(db, tenant, ticket, history.review(db, tenant, ticket))


MUTATIONS = {"impactReview", "impactRepair", "impactApply"}
HANDLERS = {"impactReview": lifecycle.furnish, "impactApply": lifecycle.apply,
            "impactRepair": lifecycle.refresh, "impactView": read}
