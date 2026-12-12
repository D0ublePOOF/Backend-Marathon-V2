from app.assets import catalog


def from_desktop(body):
    options = catalog("desktop")
    nodes = []
    for card in body.get("flow", []):
        quorum = card.get("threshold", "one")
        if quorum not in options["quorum"]:
            raise ValueError("Unknown desktop voting threshold")
        nodes.append({"name": card["caption"], "mode": options["quorum"][quorum],
                      "approvers": card["reviewers"]})
    return {"required_fields": body.get("fields", []), "nodes": nodes}
