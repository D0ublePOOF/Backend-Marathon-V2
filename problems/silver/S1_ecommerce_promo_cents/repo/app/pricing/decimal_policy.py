from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")

def yuan_to_cents(value) -> int:
    return int((Decimal(str(value or "0")) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))

