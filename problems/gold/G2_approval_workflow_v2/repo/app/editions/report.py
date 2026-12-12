from app.editions.fields import field_delta
from app.editions.identity import named_nodes
from app.editions.node_delta import node_delta


def edition_diff(body):
    before, after = body["before"], body["after"]
    before_nodes = named_nodes(before)
    after_nodes = named_nodes(after)
    return {"code": after["code"], "from": before["version"], "to": after["version"],
            "fields": field_delta(before["required_fields"], after["required_fields"]),
            "nodes": list(node_delta(before_nodes, after_nodes))}
