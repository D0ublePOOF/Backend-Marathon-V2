from shift_window import contains

def active(member):
    grants = set()
    for period in member.get("relief", []):
        if contains(period, member["shift"]):
            grants.update(period.get("actions", []))
    return grants

