def compare(expected, actual):
    for account, observed in actual.items():
        if account in expected and observed != expected[account]:
            yield account, str(expected[account]), str(observed), "amount", str(observed - expected[account])
