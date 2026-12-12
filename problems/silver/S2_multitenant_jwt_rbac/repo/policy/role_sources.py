def names(member):
    direct = [str(value).strip() for value in member.get("roles", []) if str(value).strip()]
    old = str(member.get("roster", ""))
    direct.extend(value.strip() for value in old.split("|") if value.strip())
    return direct

