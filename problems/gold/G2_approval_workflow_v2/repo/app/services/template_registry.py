from app.compat.desktop import from_desktop
from app.compat.staff import roster


def compile_template(body):
    if "flow" in body:
        body = from_desktop(body)
    required = body.get("required_fields", [])
    if not isinstance(required, list) or not all(isinstance(field,str) and field.strip() for field in required):
        raise ValueError("Invalid required field list")
    source = body.get("nodes")
    if not isinstance(source, list) or not source:
        raise ValueError("A template needs a step")
    stages = []
    for node in source:
        name = node.get("name")
        mode = node.get("mode", "ANY")
        if not isinstance(name,str) or not name.strip() or mode not in ("ANY","ALL"):
            raise ValueError("Invalid step definition")
        stages.append({"name": name, "mode": mode, "approvers": roster(node.get("approvers"))})
    return {"required_fields": list(dict.fromkeys(required)), "nodes": stages}
