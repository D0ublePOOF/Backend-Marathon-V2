from app.editions.reviewers import reviewer_delta


def node_added(key, after):
    return {"name": key[0], "appearance": key[1], "kind": "added", "to": after[0]}


def node_removed(key, before):
    return {"name": key[0], "appearance": key[1], "kind": "removed", "from": before[0]}


def node_changed(key, before, after):
    old_pos, previous = before
    new_pos, current = after
    votes = reviewer_delta(previous["approvers"], current["approvers"])
    changed = old_pos != new_pos or previous["mode"] != current["mode"] or any(votes.values())
    if not changed:
        return None
    return {"name": key[0], "appearance": key[1], "kind": "changed", "from": old_pos, "to": new_pos,
            "before_mode": previous["mode"], "after_mode": current["mode"], **votes}
