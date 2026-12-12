def active_grants(member):
    grants = set()
    for period in member.get("relief", []):
        if period["from"] < member["shift"] < period["until"]:
            grants.update(period["actions"])
    return grants
