from app.legacy.v1_discount_adapter import check_min_spend, fixed_coupon_value
from app.pricing.register import discount_for


class PromoValidationError(ValueError):
    pass


def calculate_discounts(subtotal_cents, coupons):
    if any(not check_min_spend(subtotal_cents, c) for c in coupons):
        raise PromoValidationError("coupon threshold not met")
    amount = subtotal_cents - sum(fixed_coupon_value(c) for c in coupons if c.coupon_type == "fixed")
    for c in coupons:
        if c.coupon_type == "percent":
            amount -= discount_for(max(0, amount), c.percent_off)
    return subtotal_cents - amount, amount
