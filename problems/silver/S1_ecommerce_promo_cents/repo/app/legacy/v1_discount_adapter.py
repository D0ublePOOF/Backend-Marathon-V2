from decimal import Decimal
from app.pricing.currency import to_cents


def check_min_spend(subtotal_cents, coupon):
    return subtotal_cents >= Decimal(coupon.min_spend_yuan or "0")


def fixed_coupon_value(coupon):
    return to_cents(coupon.amount_off_yuan)
