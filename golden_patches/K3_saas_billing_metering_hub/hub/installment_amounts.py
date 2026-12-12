def installments(principal, weights):
    weights = list(map(int, weights))
    denominator = sum(weights)
    cumulative = previous = 0
    amounts = []
    for weight in weights:
        cumulative += weight
        quotient, remainder = divmod(principal * cumulative, denominator)
        half = 2 * remainder
        settled = quotient + int(half > denominator or (half == denominator and quotient % 2 == 1))
        amounts.append(str(settled - previous))
        previous = settled
    return amounts
