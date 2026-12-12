from .decimal_policy import yuan_to_cents

def qualifies(subtotal_cents, coupon) -> bool:
    return int(subtotal_cents) >= yuan_to_cents(coupon.min_spend_yuan)

