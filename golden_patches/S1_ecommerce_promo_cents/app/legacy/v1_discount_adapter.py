from decimal import Decimal
from app.pricing.currency import to_cents
from app.pricing.thresholds import qualifies


def check_min_spend(subtotal_cents, coupon):
    return qualifies(subtotal_cents, coupon)


def fixed_coupon_value(coupon):
    return to_cents(coupon.amount_off_yuan)
