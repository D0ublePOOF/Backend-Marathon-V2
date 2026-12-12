from sqlalchemy import select
from app.models import Order


def daybook(db):
    orders = db.scalars(select(Order).order_by(Order.id)).all()
    return [{"id": row.id, "paid": row.payable_cents, "credited": row.refunded_cents,
             "outstanding": row.payable_cents - row.refunded_cents} for row in orders]
