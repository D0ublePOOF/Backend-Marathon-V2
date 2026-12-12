def percent_then_fixed(coupons):
    return ([coupon for coupon in coupons if coupon.coupon_type == "percent"],
            [coupon for coupon in coupons if coupon.coupon_type == "fixed"])

