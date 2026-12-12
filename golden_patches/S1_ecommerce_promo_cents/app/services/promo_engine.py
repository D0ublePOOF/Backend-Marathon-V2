from app.legacy.v1_discount_adapter import check_min_spend, fixed_coupon_value
from app.pricing.register import discount_for
from app.pricing.coupon_order import percent_then_fixed
from app.pricing.order_totals import payable
from app.pricing.discount_state import apply_percent
from app.pricing.coupon_limits import clamp_percent


class PromoValidationError(ValueError):
    pass


def calculate_discounts(subtotal_cents, coupons):
    if any(not check_min_spend(subtotal_cents, c) for c in coupons):
        raise PromoValidationError("coupon threshold not met")
    percent, fixed = percent_then_fixed(coupons)
    amount = int(subtotal_cents)
    for c in percent:
        amount = apply_percent(amount, discount_for(max(0, amount), clamp_percent(c.percent_off)))
    amount = payable(amount, sum(fixed_coupon_value(c) for c in fixed))
    return subtotal_cents - amount, amount
