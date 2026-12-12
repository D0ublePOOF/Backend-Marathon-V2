def compare(expected, actual):
    for account in sorted(expected.keys() | actual.keys()):
        planned = expected.get(account)
        observed = actual.get(account)
        if planned is None:
            yield account, None, str(observed), "unexpected", str(observed)
        elif observed is None:
            yield account, str(planned), None, "missing", str(-planned)
        elif observed != planned:
            yield account, str(planned), str(observed), "amount", str(observed - planned)
