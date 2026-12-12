def reviewer_delta(previous, current):
    removed = set(previous) - set(current)
    added = set(current) - set(previous)
    return {"reviewers_added": [name for name in current if name in added],
            "reviewers_removed": [name for name in previous if name in removed]}
