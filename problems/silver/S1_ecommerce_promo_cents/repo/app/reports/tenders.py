from fastapi import APIRouter, HTTPException, Request
from app.models import Order
from app.pricing.allocation import tender_balances

router = APIRouter()


def split_order(request, order_id, pairs, legacy):
    with request.app.state.SessionLocal() as db:
        order = db.get(Order, order_id)
        if order is None:
            raise HTTPException(404, detail="not_found")
        try:
            balance, names, cents = tender_balances(order, pairs, legacy=legacy)
        except (TypeError, ValueError, KeyError):
            raise HTTPException(400, detail="invalid_tender") from None
        if legacy:
            return {"sale": order_id, "due": balance, "purses": [
                {"register": name, "net": share} for name, share in zip(names, cents)]}
        return {"order_id": order_id, "outstanding_cents": balance, "shares": [
            {"channel": name, "cents": share} for name, share in zip(names, cents)]}


@router.post("/api/orders/{order_id}/tender-preview")
def preview(order_id: int, packet: dict, request: Request):
    return split_order(request, order_id, packet.get("channels"), False)


@router.post("/counter/v1/tenders/{order_id}")
def counter_preview(order_id: int, packet: dict, request: Request):
    return split_order(request, order_id, packet.get("purses"), True)
