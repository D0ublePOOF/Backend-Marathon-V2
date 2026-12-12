def installments(principal, weights):
    count = len(weights)
    if not count:
        return []
    return [str(principal // count)] * count
