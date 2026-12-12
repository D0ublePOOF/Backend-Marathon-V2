def assigned(member):
    direct = list(member.get("roles", []))
    roster = str(member.get("roster", "")).strip()
    if roster:
        direct.append(roster)
    return direct
