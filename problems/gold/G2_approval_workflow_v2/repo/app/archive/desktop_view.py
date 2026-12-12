from app.assets import catalog


def desktop_view(ticket):
    labels = catalog("desktop")["status"]
    return {"serial": ticket["id"], "sheet": ticket["template_code"],
            "edition": ticket["template_version"], "cycle": ticket["round_no"],
            "step": ticket["current_node_index"] + 1, "label": labels[ticket["status"]]}
