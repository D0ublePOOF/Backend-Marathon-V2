from errors import Rejected


def choices(command, differences):
    supplied = command.get("dispositions")
    if not isinstance(supplied, list) or not supplied or len(supplied) > 512:
        raise Rejected("INVALID")
    result = {}
    for item in supplied:
        if not isinstance(item, dict):
            raise Rejected("INVALID")
        account = item.get("account")
        decision = item.get("result")
        if not isinstance(account, str) or not account or account in result or decision not in ("ack", "carry"):
            raise Rejected("INVALID")
        result[account] = decision
    expected = {row["account"] for row in differences}
    if result.keys() != expected:
        raise Rejected("COVERAGE")
    return sorted(result.items())
