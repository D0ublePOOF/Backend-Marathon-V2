def distribute(amount, lines, due):
    total = sum(int(row["weight"]) for row in lines)
    result = {}
    for row in lines:
        invoice = row["invoice"]
        result[invoice] = min(due[invoice], round(amount * int(row["weight"]) / total))
    return result
