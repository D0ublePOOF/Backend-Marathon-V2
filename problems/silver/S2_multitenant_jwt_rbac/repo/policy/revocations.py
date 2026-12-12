def apply(codes, member):
    return set(codes).difference(member.get("withdrawn", []))

